import asyncio
import os
import secrets
import requests
from contextlib import asynccontextmanager
from dotenv import load_dotenv


from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Query, UploadFile
from sqlmodel import Session, select #Session para abrir una conversación y select funcion para hacer consultas
from datetime import date, datetime, timedelta
from pathlib import Path
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from database import engine           
from modelos import Cita, CitaNueva, CitaPanelNueva, Cliente, CodigoWhatsApp, Login, PedirCodigo

from reglas import dentro_de_horario, hay_solape, huecos_libres
from seguridad import (MINUTOS_CODIGO, comprobar_codigo, crear_token, es_el_tatuador, gastar_codigo,
                       normalizar_telefono, nuevo_codigo, solo_cliente, solo_tatuador)

from seguridad import solo_bot

MINUTOS_ENTRE_REVISIONES = 30


async def revisar_recordatorios_siempre():
    """Bucle que no acaba: cada 30 minutos manda los recordatorios que falten."""
    while True:
        try:
            # enviar_recordatorios usa requests, que bloquea. En otro hilo no congela la API mientras espera.
            await asyncio.to_thread(enviar_recordatorios)
        except Exception as e:          # si algo falla, lo apuntamos y lo intentamos en la siguiente vuelta
            print("Error al revisar recordatorios:", e)
        await asyncio.sleep(MINUTOS_ENTRE_REVISIONES * 60)


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI):
    """Lo de antes del yield pasa al arrancar la API; lo de después, al apagarla."""
    tarea = asyncio.create_task(revisar_recordatorios_siempre())
    yield
    tarea.cancel()


app = FastAPI(lifespan=ciclo_de_vida)

load_dotenv()
CLAVE_NOTIFICAR = os.getenv("CLAVE_NOTIFICAR")
URL_BOT = "http://127.0.0.1:8001/notificar"
URL_BOT_PRESUPUESTO = "http://127.0.0.1:8001/notificar-presupuesto"   # aviso con botones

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


# 👤 Quién entra: Cualquiera (sin credencial): comprobar que la API está encendida
@app.get("/")
def inicio():
    return {"mensaje": "Hola, soy la API del tatuador"}


# 👤 Quién entra: Tatuador (token): el panel ve TODAS las citas
@app.get("/citas")#Enseña todas las citas
def listar_citas(_: dict = Depends(solo_tatuador)):   #solo el tatuador ve TODAS las citas
    with Session(engine) as sesion: # abre la conversión  con la nase de datos
        # join: junta cada cita con su cliente (SELECT ... FROM cita JOIN cliente)
        filas = sesion.exec(select(Cita, Cliente).join(Cliente)).all()
        # los datos de la cita + el nombre del cliente, para que el panel no enseñe solo un número
        return [{**cita.model_dump(), "cliente_nombre": cliente.nombre} for cita, cliente in filas]


def guardar_cita(datos: CitaNueva, estado: str = "pendiente") -> Cita:
    """Comprueba horario y hueco, busca o crea el cliente y guarda la cita.
    La usan todos los endpoints que crean citas (bot, cliente web, tatuador).
    El estado lo decide cada endpoint, nunca los datos que llegan de fuera."""
    if not dentro_de_horario(datos.inicio, datos.fin):
        raise HTTPException(status_code=400, detail="Fuera del horario del estudio")

    datos.telefono = normalizar_telefono(datos.telefono)  # web y WhatsApp → mismo formato, mismo cliente

    with Session(engine) as sesion:
        if hay_solape(sesion, datos.inicio, datos.fin):
            raise HTTPException(status_code=409, detail="Ese hueco ya está ocupado")

        cliente = sesion.exec(select(Cliente).where(Cliente.telefono == datos.telefono)).first()
        if cliente is None:                      # no existe → lo creamos
            cliente = Cliente(nombre=datos.nombre, telefono=datos.telefono)
            sesion.add(cliente)
            sesion.flush()                       # le da un id sin guardar aún

        cita = Cita.model_validate(datos, update={"cliente_id": cliente.id, "estado": estado})
        sesion.add(cita)
        sesion.commit()
        sesion.refresh(cita)
        return cita


# Bot de WhatsApp (clave X-Clave): reserva para el teléfono que le escribe
@app.post("/citas")
def crear_cita(datos: CitaNueva, _: None = Depends(solo_bot)):   # 🔒 solo el bot
    """El bot crea una cita para el teléfono que le escribe por WhatsApp."""
    return guardar_cita(datos)


# 👤 Quién entra: Tatuador (token): apunta una cita desde el panel (el cliente ha llamado o ha ido al estudio)
@app.post("/panel/citas")
def crear_cita_panel(datos: CitaPanelNueva, tareas: BackgroundTasks, _: dict = Depends(solo_tatuador)):  # 🔒
    """Entra ya confirmada: el tatuador lo ha hablado con el cliente. Se le avisa por WhatsApp."""
    if not 11 <= len(normalizar_telefono(datos.telefono)) <= 15:
        raise HTTPException(status_code=400, detail="Ese teléfono no parece válido")
    cita = guardar_cita(datos, estado="confirmada")   # si algo no cuadra, lanza el error y no se avisa

    with Session(engine) as sesion:
        cliente = sesion.get(Cliente, cita.cliente_id)        # el dueño de la cita
        mensaje = f"¡Hola {cliente.nombre}! El tatuador te ha apuntado una cita para el {cita.inicio:%d/%m a las %H:%M}."
        if cita.presupuesto is not None:
            mensaje += f" El precio es de {cita.presupuesto:g} €."
        mensaje += " Si no te viene bien, escríbeme por aquí y la cancelamos."
        tareas.add_task(avisar_cliente, cliente.telefono, mensaje)   # después de responder al panel
    return cita


# Tatuador (token): cancela desde el panel y se avisa al cliente
@app.patch("/citas/{id_cita}/cancelar")
def cancelar_cita(id_cita: int, tareas: BackgroundTasks, _: dict = Depends(solo_tatuador)):  # 🔒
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

# Cualquiera (sin credencial): la web y el bot consultan las horas libres
@app.get("/huecos")
def ver_huecos(fecha: date, duracion_horas: int = 1):
    with Session(engine) as sesion:
        return huecos_libres(sesion, fecha, duracion_horas)


def guardar_imagen(id_cita: int, archivo: UploadFile) -> Cita:
    """Comprueba la foto y la guarda en la cita. La usan el bot y el cliente web."""
    with Session(engine) as sesion:
        cita = sesion.get(Cita, id_cita)
        if cita is None:
            raise HTTPException(status_code=404, detail="No existe esa cita")

        extension = Path(archivo.filename).suffix.lower()       # ".jpg", ".png"...
        
        if extension not in EXTENSIONES_PERMITIDAS:
            raise HTTPException(status_code=400, detail="Solo se admiten imágenes JPG, PNG o WEBP")
        
        # Nombre al azar e imposible de adivinar: con "cita_7.jpg" cualquiera podía ir probando 1, 2, 3...
        nombre = f"{secrets.token_urlsafe(16)}{extension}"     # "kX9f2Lq8vT0aZp3mW1yB_g.jpg"

        contenido = archivo.file.read()                       # leemos los bytes
        if len(contenido) > TAMANO_MAXIMO:                    # len() = cuántos bytes pesa
            raise HTTPException(status_code=413, detail="La imagen no puede pasar de 5 MB")
        (CARPETA_IMAGENES / nombre).write_bytes(contenido)    # guardamos lo leído

        if cita.imagen:                                       # si ya tenía foto, borramos la vieja
            (CARPETA_IMAGENES / Path(cita.imagen).name).unlink(missing_ok=True)

        cita.imagen = f"imagenes/{nombre}"              # en la BD, solo la ruta
        sesion.add(cita)
        sesion.commit()
        sesion.refresh(cita)
        return cita


# 👤 Quién entra: Bot de WhatsApp (clave X-Clave): guarda la foto que le han mandado por el chat
@app.post("/citas/{id_cita}/imagen")
def subir_imagen(id_cita: int, archivo: UploadFile, _: None = Depends(solo_bot)):  # 🔒 solo el bot
    return guardar_imagen(id_cita, archivo)


# 👤 Quién entra: Cliente (token): sube la foto de una cita SUYA
@app.post("/mis-citas/{id_cita}/imagen")
def subir_mi_imagen(id_cita: int, archivo: UploadFile, usuario: dict = Depends(solo_cliente)):  # 🔒 cliente
    with Session(engine) as sesion:
        cita = sesion.get(Cita, id_cita)
        cliente = sesion.exec(select(Cliente).where(Cliente.telefono == usuario["telefono"])).first()
        if cita is None or cliente is None or cita.cliente_id != cliente.id:   # ¿es tuya?
            raise HTTPException(status_code=404, detail="No tienes ninguna cita con ese número")
    return guardar_imagen(id_cita, archivo)


# 👤 Quién entra: Tatuador (token): pone el precio y se avisa al cliente para que lo acepte
@app.patch("/citas/{id_cita}/presupuesto")
def enviar_presupuesto(id_cita: int, tareas: BackgroundTasks,
                       presupuesto: float = Query(ge=0),     # obligatorio; 0 € vale (consultas gratis)
                       _: dict = Depends(solo_tatuador)):  # 🔒
    with Session(engine) as sesion:
        cita = sesion.get(Cita, id_cita)
        if cita is None:
            raise HTTPException(status_code=404, detail="No existe esa cita")
        # "presupuestada" también vale: así el tatuador puede corregir el precio antes de que conteste
        if cita.estado not in ("pendiente", "presupuestada"):
            raise HTTPException(status_code=409, detail=f"No se puede presupuestar una cita {cita.estado}")

        cita.estado = "presupuestada"     # aún NO está confirmada: falta que el cliente diga que sí
        cita.presupuesto = presupuesto
        sesion.add(cita)
        sesion.commit()
        sesion.refresh(cita)

        cliente = sesion.get(Cliente, cita.cliente_id)        # buscamos al dueño de la cita
        # Solo el precio y la cita; el bot añade los botones (o, si fallan, el enlace a «Mis citas»)
        mensaje = (f"¡Hola {cliente.nombre}! El presupuesto de tu cita del {cita.inicio:%d/%m a las %H:%M} "
                   f"es de {presupuesto:g} €.")
        tareas.add_task(avisar_presupuesto, cliente.telefono, cita.id, presupuesto, mensaje)   # después de responder al panel

        return cita


def responder_presupuesto(telefono: str, id_cita: int, acepta: bool, precio: float | None = None) -> Cita:
    """Lógica común para aceptar o rechazar. Comprueba que la cita es de ese teléfono
    y que tiene un presupuesto esperando respuesta; si no, lanza HTTPException.
    precio: el que vio el cliente (lo manda el bot, va en el botón). La web no lo manda."""
    with Session(engine) as sesion:
        cita = sesion.get(Cita, id_cita)
        cliente = sesion.exec(select(Cliente).where(Cliente.telefono == telefono)).first()

        if cita is None or cliente is None or cita.cliente_id != cliente.id:
            raise HTTPException(status_code=404, detail="No tienes ninguna cita con ese número")
        if cita.estado != "presupuestada":
            raise HTTPException(status_code=409, detail=f"Esa cita no tiene presupuesto pendiente (está {cita.estado})")
        # Un botón viejo no puede aceptar un precio nuevo. Comparamos en céntimos para que 90.5 y 90.50 sean iguales.
        if precio is not None and round(precio * 100) != round(cita.presupuesto * 100):
            raise HTTPException(status_code=409,
                                detail=f"El precio ha cambiado: ahora es de {cita.presupuesto:g} €")

        if acepta:
            cita.estado = "confirmada"    # ahora sí: el cliente ha aceptado el precio
        else:
            cita.estado = "cancelada"     # no acepta → se libera el hueco
        sesion.add(cita)
        sesion.commit()
        sesion.refresh(cita)
        return cita
    
    
    
# 👤 Quién entra: Bot de WhatsApp (clave X-Clave): ¿conocemos ya a quien escribe?
@app.get("/clientes/{telefono}")
def ver_cliente(telefono: str, _: None = Depends(solo_bot)):
    """El nombre del cliente, o None si es nuevo. Así el bot no se lo vuelve a preguntar."""
    with Session(engine) as sesion:
        cliente = sesion.exec(select(Cliente).where(Cliente.telefono == normalizar_telefono(telefono))).first()
        return {"nombre": cliente.nombre if cliente else None}


# 👤 Quién entra: Bot de WhatsApp (clave X-Clave): citas del teléfono que le escribe
@app.get("/clientes/{telefono}/citas")
def citas_de_cliente(telefono: str, _: None = Depends(solo_bot)):
    with Session(engine) as sesion:
        cliente = sesion.exec(select(Cliente).where(Cliente.telefono == telefono)).first()
        if cliente is None:
            return []                       # no ha reservado nunca → lista vacía
        consulta = select(Cita).where(Cita.cliente_id == cliente.id).order_by(Cita.inicio)
        return sesion.exec(consulta).all()
    
    
# 👤 Quién entra: Bot de WhatsApp (clave X-Clave): cancela una cita de ese teléfono
@app.patch("/clientes/{telefono}/citas/{id_cita}/cancelar")
def cancelar_cita_de_cliente(telefono: str, id_cita: int, _: None = Depends(solo_bot)):
    with Session(engine) as sesion:
        cita = sesion.get(Cita, id_cita)
        cliente = sesion.exec(select(Cliente).where(Cliente.telefono == telefono)).first()

        if cita is None or cliente is None or cita.cliente_id != cliente.id:
            raise HTTPException(status_code=404, detail="No tienes ninguna cita con ese número")
        if cita.estado not in ("pendiente", "presupuestada", "confirmada"):
            raise HTTPException(status_code=409, detail=f"Esa cita ya está {cita.estado}")

        cita.estado = "cancelada"
        sesion.add(cita)
        sesion.commit()
        sesion.refresh(cita)
        return cita                                # lo cancela el propio cliente → el bot ya le contesta


# 👤 Quién entra: Bot de WhatsApp (clave X-Clave): el cliente pulsa "Aceptar" → confirmada
@app.patch("/clientes/{telefono}/citas/{id_cita}/aceptar")
def aceptar_presupuesto_bot(telefono: str, id_cita: int, precio: float = Query(ge=0),
                            _: None = Depends(solo_bot)):
    return responder_presupuesto(telefono, id_cita, acepta=True, precio=precio)


# 👤 Quién entra: Bot de WhatsApp (clave X-Clave): el cliente pulsa "Rechazar" → cancelada
@app.patch("/clientes/{telefono}/citas/{id_cita}/rechazar")
def rechazar_presupuesto_bot(telefono: str, id_cita: int, precio: float = Query(ge=0),
                             _: None = Depends(solo_bot)):
    return responder_presupuesto(telefono, id_cita, acepta=False, precio=precio)
    
    
# ─── Entrar: el cliente con un código de WhatsApp, el tatuador con correo ───

# 👤 Quién entra: Cualquiera: pide un código para su móvil y le llega por WhatsApp
@app.post("/login/codigo")
def pedir_codigo(datos: PedirCodigo):
    """Paso 1: genera 6 cifras y se las manda por WhatsApp. Solo quien tiene ese móvil las verá."""
    telefono = normalizar_telefono(datos.telefono)
    if not 11 <= len(telefono) <= 15:
        raise HTTPException(status_code=400, detail="Ese teléfono no parece válido")

    codigo = nuevo_codigo(telefono)
    enviado = avisar_cliente(telefono, f"Tu código para entrar en Tinta. es {codigo}. "
                                       f"Caduca en {MINUTOS_CODIGO} minutos. Si no lo has pedido tú, ignora este mensaje.")
    if not enviado:
        gastar_codigo(telefono)          # no ha llegado → que pueda pedir otro sin esperar
        raise HTTPException(status_code=503, detail="No hemos podido enviarte el WhatsApp. Prueba en un momento")
    return {"enviado": True}


# 👤 Quién entra: Cualquiera con el código que le ha llegado: recibe su token de cliente
@app.post("/login/verificar")
def verificar_codigo(datos: CodigoWhatsApp):
    """Paso 2: si el código vale, entra. Si es su primera vez, se le crea la ficha (con su nombre)."""
    telefono = normalizar_telefono(datos.telefono)
    comprobar_codigo(telefono, datos.codigo)         # si no vale, lanza el error y no sigue

    with Session(engine) as sesion:
        cliente = sesion.exec(select(Cliente).where(Cliente.telefono == telefono)).first()
        if cliente is None:                          # nunca ha reservado: primera vez
            nombre = (datos.nombre or "").strip()
            if len(nombre) < 2:
                return {"falta_nombre": True}        # el código sigue valiendo: el front pide el nombre y vuelve
            cliente = Cliente(nombre=nombre, telefono=telefono)
            sesion.add(cliente)
            sesion.commit()
            sesion.refresh(cliente)

        gastar_codigo(telefono)                      # un código, una sola vez
        return {"token": crear_token("cliente", cliente.nombre, cliente.telefono)}


# 👤 Quién entra: Solo el tatuador: correo y contraseña del .env
@app.post("/login")
def iniciar_sesion(datos: Login):
    """Los clientes ya no tienen contraseña: entran con el código de WhatsApp."""
    if not es_el_tatuador(datos.email, datos.contrasena):
        raise HTTPException(status_code=401, detail="Correo o contraseña incorrectos")
    return {"token": crear_token("tatuador", "Tatuador")}


# ─── Zona del cliente (web): el teléfono sale del TOKEN, no de la URL ────────

# 👤 Quién entra: Cliente (token): sus citas; el teléfono sale del token
@app.get("/mis-citas")
def mis_citas(usuario: dict = Depends(solo_cliente)):
    return citas_de_cliente(usuario["telefono"])

# 👤 Quién entra: Cliente (token): reserva a su nombre; el teléfono sale del token
@app.post("/mis-citas")
def reservar_mi_cita(datos: CitaNueva, usuario: dict = Depends(solo_cliente)):  # 🔒 cliente
    """El cliente reserva desde la web: su nombre y su teléfono salen del token, no del formulario."""
    datos.nombre = usuario["nombre"]
    datos.telefono = usuario["telefono"]
    return guardar_cita(datos)

# 👤 Quién entra: Cliente (token): cancela una cita suya
@app.patch("/mis-citas/{id_cita}/cancelar")
def cancelar_mi_cita(id_cita: int, usuario: dict = Depends(solo_cliente)):
    return cancelar_cita_de_cliente(usuario["telefono"], id_cita)   # reutiliza la comprobación "¿es tuya?"

# 👤 Quién entra: Cliente (token): acepta el presupuesto de una cita suya → confirmada
@app.patch("/mis-citas/{id_cita}/aceptar")
def aceptar_presupuesto(id_cita: int, usuario: dict = Depends(solo_cliente)):
    return responder_presupuesto(usuario["telefono"], id_cita, acepta=True)

# 👤 Quién entra: Cliente (token): rechaza el presupuesto de una cita suya → cancelada
@app.patch("/mis-citas/{id_cita}/rechazar")
def rechazar_presupuesto(id_cita: int, usuario: dict = Depends(solo_cliente)):
    return responder_presupuesto(usuario["telefono"], id_cita, acepta=False)


def avisar_cliente(telefono: str, mensaje: str) -> bool:
    """Pide al bot que envíe un WhatsApp al cliente. Si el bot está apagado, no rompe nada.
    Devuelve True si el bot dijo que sí (el login con código lo necesita saber)."""
    try:
        respuesta = requests.post(URL_BOT, headers={"X-Clave": CLAVE_NOTIFICAR},
                                  json={"telefono": telefono, "mensaje": mensaje}, timeout=10)
        respuesta.raise_for_status()
        return True
    except requests.RequestException as e:
        print("No se pudo avisar al bot:", e)
        return False    


def enviar_recordatorios():
    """Recorre las citas confirmadas sin aviso. A las que empiezan en menos de 24 h
    les manda un WhatsApp y marca aviso_enviado = True para no repetirlo."""
    ahora = datetime.now()
    with Session(engine) as sesion:
        consulta = select(Cita, Cliente).join(Cliente).where(
            Cita.estado == "confirmada",
            Cita.aviso_enviado == False,   # noqa: E712 (SQLModel necesita == False, no "not")
        )
        for cita, cliente in sesion.exec(consulta).all():
            falta = cita.inicio - ahora
            if falta <= timedelta(0) or falta > timedelta(hours=24):
                continue                  # ya pasó, o aún queda más de un día

            mensaje = (f"¡Hola {cliente.nombre}! Te recuerdo tu cita del "
                       f"{cita.inicio:%d/%m a las %H:%M} en el estudio. ¡Te esperamos! 💉")
            if avisar_cliente(cliente.telefono, mensaje):
                cita.aviso_enviado = True # solo si el bot lo ha enviado; si no, se reintenta en 30 min
                sesion.add(cita)
                sesion.commit()
                print(f"Recordatorio enviado: cita {cita.id} a {cliente.telefono}")


def avisar_presupuesto(telefono: str, id_cita: int, precio: float, mensaje: str) -> bool:
    """Pide al bot que mande el presupuesto con los botones Aceptar / Rechazar.
    Si el bot está apagado, no rompe nada: el cliente lo verá igual en «Mis citas»."""
    try:
        respuesta = requests.post(URL_BOT_PRESUPUESTO, headers={"X-Clave": CLAVE_NOTIFICAR},
                                  json={"telefono": telefono, "id_cita": id_cita,
                                        "precio": precio, "mensaje": mensaje}, timeout=20)
        respuesta.raise_for_status()
        return True
    except requests.RequestException as e:
        print("No se pudo avisar al bot del presupuesto:", e)
        return False
