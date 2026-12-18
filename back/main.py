import os
import requests
from dotenv import load_dotenv


from fastapi import BackgroundTasks, FastAPI, HTTPException, UploadFile
from sqlmodel import Session, select #Session para abrir una conversación y select funcion para hacer consultas
from datetime import date
from pathlib import Path
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from database import engine           
from modelos import Cita, CitaNueva, Cliente          

from reglas import dentro_de_horario, hay_solape, huecos_libres

app = FastAPI()

load_dotenv()
CLAVE_NOTIFICAR = os.getenv("CLAVE_NOTIFICAR")
URL_BOT = "http://127.0.0.1:8001/notificar"

# CORS: permite que la web de Angular (localhost:4200) llame a esta API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:4200", "http://127.0.0.1:4200"],
    allow_methods=["*"],
    allow_headers=["*"],
)

CARPETA_IMAGENES = Path(__file__).parent / "imagenes"
CARPETA_IMAGENES.mkdir(exist_ok=True)
app.mount("/imagenes",                              # 1. la dirección
          StaticFiles(directory=CARPETA_IMAGENES),  # 2. la carpeta de donde saca los archivos
          name="imagenes")                          # 3. un nombre interno (casi nunca se usa)
EXTENSIONES_PERMITIDAS = {".jpg", ".jpeg", ".png", ".webp"}
TAMANO_MAXIMO = 5 * 1024 * 1024 


@app.get("/")
def inicio():
    return {"mensaje": "Hola, soy la API del tatuador"}


@app.get("/citas")#Enseña todas las citas
def listar_citas():
    with Session(engine) as sesion: # abre la conversión  con la nase de datos
        return sesion.exec(select(Cita)).all()
        #Le pedimos Select * from citas.....
        
@app.post("/citas")          # HTTP: alguien ENVÍA una cita nueva
def crear_cita(datos: CitaNueva):
    
    if not dentro_de_horario(datos.inicio, datos.fin):
        raise HTTPException(status_code=400, detail="Fuera del horario del estudio")
    
    with Session(engine) as sesion:
        
        if hay_solape(sesion, datos.inicio, datos.fin):
            raise HTTPException(status_code=409, detail="Ese hueco ya está ocupado")
        
        cliente = sesion.exec(select(Cliente).where(Cliente.telefono == datos.telefono)).first()
        if cliente is None:                      # no existe → lo creamos
            cliente = Cliente(nombre=datos.nombre, telefono=datos.telefono)
            sesion.add(cliente)
            sesion.flush()                       # le da un id sin guardar aún

        cita = Cita.model_validate(datos, update={"cliente_id": cliente.id}) 
        
        sesion.add(cita)     # BD: la mete en el carrito (esto sería el INSERT)
        sesion.commit()      # la guarda de verdad
        sesion.refresh(cita) # la recarga para tener su id
        return cita
    
@app.patch("/citas/{id_cita}/cancelar")
def cancelar_cita(id_cita: int,tareas: BackgroundTasks):
    with Session(engine) as sesion:
        cita = sesion.get(Cita, id_cita)          # busca la cita por su id
        if cita is None:
            raise HTTPException(status_code=404, detail="No existe esa cita")
        if cita.estado == "cancelada":            # ya cancelada → no avisamos dos veces
            raise HTTPException(status_code=409, detail="Esa cita ya está cancelada")

        cita.estado = "cancelada"                 # cambiamos solo el estado
        sesion.add(cita)
        sesion.commit()
        sesion.refresh(cita)

        cliente = sesion.get(Cliente, cita.cliente_id)        # el dueño de la cita
        mensaje = f"Hola {cliente.nombre}, sentimos decirte que tu cita del {cita.inicio:%d/%m a las %H:%M} ha sido cancelada. Escríbenos si quieres buscar otro hueco 🙏"
        tareas.add_task(avisar_cliente, cliente.telefono, mensaje)   # lo cancela el tatuador → avisamos al cliente
        return cita

@app.get("/huecos")
def ver_huecos(fecha: date, duracion_horas: int = 1):
    with Session(engine) as sesion:
        return huecos_libres(sesion, fecha, duracion_horas)


@app.post("/citas/{id_cita}/imagen")
def subir_imagen(id_cita: int, archivo: UploadFile):
    with Session(engine) as sesion:
        cita = sesion.get(Cita, id_cita)
        if cita is None:
            raise HTTPException(status_code=404, detail="No existe esa cita")

        extension = Path(archivo.filename).suffix.lower()       # ".jpg", ".png"...
        
        if extension not in EXTENSIONES_PERMITIDAS:
            raise HTTPException(status_code=400, detail="Solo se admiten imágenes JPG, PNG o WEBP")
        
        nombre = f"cita_{id_cita}{extension}" # "cita_7.jpg"

        contenido = archivo.file.read()                       # leemos los bytes
        if len(contenido) > TAMANO_MAXIMO:                    # len() = cuántos bytes pesa
            raise HTTPException(status_code=413, detail="La imagen no puede pasar de 5 MB")
        (CARPETA_IMAGENES / nombre).write_bytes(contenido)    # guardamos lo leído

        cita.imagen = f"imagenes/{nombre}"              # en la BD, solo la ruta
        sesion.add(cita)
        sesion.commit()
        sesion.refresh(cita)
        return cita


@app.patch("/citas/{id_cita}/confirmar")
def confirmar_cita(id_cita: int, tareas: BackgroundTasks, presupuesto: float = 0):  # sin presupuesto → 0 € (consultas gratis)
    with Session(engine) as sesion:
        cita = sesion.get(Cita, id_cita)
        if cita is None:
            raise HTTPException(status_code=404, detail="No existe esa cita")
        if cita.estado != "pendiente":
            raise HTTPException(status_code=409, detail=f"No se puede confirmar una cita {cita.estado}")

        cita.estado = "confirmada"
        cita.presupuesto = presupuesto
        sesion.add(cita)
        sesion.commit()
        sesion.refresh(cita)

        cliente = sesion.get(Cliente, cita.cliente_id)        # buscamos al dueño de la cita
        mensaje = f"¡Hola {cliente.nombre}! Tu cita del {cita.inicio:%d/%m a las %H:%M} está confirmada ✅"
        if presupuesto > 0:
            mensaje += f"\nPresupuesto: {presupuesto:g} €"
        tareas.add_task(avisar_cliente, cliente.telefono, mensaje)   # se envía después de responder al panel
        
        return cita
    
    
    
@app.get("/clientes/{telefono}/citas")
def citas_de_cliente(telefono: str):
    with Session(engine) as sesion:
        cliente = sesion.exec(select(Cliente).where(Cliente.telefono == telefono)).first()
        if cliente is None:
            return []                       # no ha reservado nunca → lista vacía
        consulta = select(Cita).where(Cita.cliente_id == cliente.id).order_by(Cita.inicio)
        return sesion.exec(consulta).all()
    
    
@app.patch("/clientes/{telefono}/citas/{id_cita}/cancelar")
def cancelar_cita_de_cliente(telefono: str, id_cita: int):
    with Session(engine) as sesion:
        cita = sesion.get(Cita, id_cita)
        cliente = sesion.exec(select(Cliente).where(Cliente.telefono == telefono)).first()

        if cita is None or cliente is None or cita.cliente_id != cliente.id:
            raise HTTPException(status_code=404, detail="No tienes ninguna cita con ese número")
        if cita.estado not in ("pendiente", "confirmada"):
            raise HTTPException(status_code=409, detail=f"Esa cita ya está {cita.estado}")

        cita.estado = "cancelada"
        sesion.add(cita)
        sesion.commit()
        sesion.refresh(cita)
        return cita                                # lo cancela el propio cliente → el bot ya le contesta
    
    
def avisar_cliente(telefono: str, mensaje: str):
    """Pide al bot que envíe un WhatsApp al cliente. Si el bot está apagado, no rompe nada."""
    try:
        requests.post(URL_BOT, headers={"X-Clave": CLAVE_NOTIFICAR},
                      json={"telefono": telefono, "mensaje": mensaje}, timeout=10)
    except requests.RequestException as e:
        print("No se pudo avisar al bot:", e)    