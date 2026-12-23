import os

from datetime import datetime, timedelta
from dotenv import load_dotenv

from langchain_chroma import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool

import api


@tool
def ver_huecos(fecha: str, duracion_horas: int) -> str:
    """Consulta las horas libres de un día para una cita de cierta duración.
    fecha: formato AAAA-MM-DD. duracion_horas: entre 1 y 4.
    Úsala SIEMPRE antes de reservar, para ofrecer al cliente horas reales."""
    try:
        huecos = api.ver_huecos(fecha, duracion_horas)
    except api.ErrorAPI as e:
        return f"Error: {e}"
    if not huecos:
        return "No hay huecos libres ese día para esa duración."
    horas = []
    for hueco in huecos:              # hueco = "2026-12-16T10:00:00"
        hora = hueco[11:16]           # nos quedamos solo con "10:00"
        horas.append(hora)
    return "Horas libres: " + ", ".join(horas)


@tool
def reservar_cita(fecha: str, hora: str, duracion_horas: int,
                  zona: str, tamano_cm: int, config: RunnableConfig,
                  descripcion: str | None = None, nombre: str | None = None,
                  sin_foto: bool = False) -> str:
    """Reserva una cita. Úsala solo cuando el cliente haya elegido una hora de las libres
    y tengas la zona del cuerpo y el tamaño aproximado en cm.
    fecha: AAAA-MM-DD. hora: HH:MM. descripcion: opcional (si no sabe qué hacerse).
    nombre: solo si es un cliente nuevo; si ya es cliente, no lo pongas.
    sin_foto: True solo si el cliente ha dicho que no tiene foto o que prefiere que le asesoren."""
    telefono = config["configurable"]["telefono"]   # ← lo pone nuestro código, la IA no lo ve

    # Sin foto y sin que haya dicho que va sin ella → no reservamos todavía (lo decide Python, no la IA)
    if telefono not in api.fotos_pendientes and not sin_foto:
        return ("Aún NO está reservada. Pregúntale si tiene una foto del diseño para mandártela "
                "o si prefiere que le asesore el tatuador.")

    inicio = datetime.fromisoformat(f"{fecha}T{hora}")
    fin = inicio + timedelta(hours=duracion_horas)  # el fin lo calcula Python, no la IA
    try:
        # Si ya es cliente, vale el nombre de su ficha; si no, el que nos haya dicho
        nombre = api.nombre_de_cliente(telefono) or nombre
        if not nombre:
            return "Es un cliente nuevo: pregúntale su nombre antes de reservar."
        cita = api.crear_cita({
            "nombre": nombre,
            "telefono": telefono,
            "inicio": inicio.isoformat(),
            "fin": fin.isoformat(),
            "zona": zona,
            "tamano_cm": tamano_cm,
            "descripcion": descripcion,
        })
    except api.ErrorAPI as e:
        return f"No se ha podido reservar: {e}"
        # Si el cliente mandó una foto por WhatsApp, la subimos a su cita (lo decide Python, no la IA)
    foto = api.fotos_pendientes.pop(telefono, None)
    if foto:
        try:
            api.subir_imagen(cita["id"], foto)
        except api.ErrorAPI as e:
            print("No se pudo subir la foto:", e)

    return f"Cita reservada (id {cita['id']}), estado pendiente de confirmar por el tatuador."


@tool
def ver_mis_citas(config: RunnableConfig) -> str:
    """Muestra las citas del cliente que está escribiendo.
    Úsala cuando pregunte por sus citas o antes de cancelar una."""
    telefono = config["configurable"]["telefono"]
    try:
        citas = api.citas_de_cliente(telefono)
    except api.ErrorAPI as e:
        return f"Error: {e}"
    if not citas:
        return "Este cliente no tiene citas."

    lineas = []
    for cita in citas:
        dia = cita["inicio"][:10]          # "2026-12-16"
        hora = cita["inicio"][11:16]       # "10:00"
        lineas.append(f"Cita {cita['id']}: {dia} a las {hora}, {cita['zona']}, estado {cita['estado']}")
    return "\n".join(lineas)


@tool
def cancelar_cita(id_cita: int, config: RunnableConfig) -> str:
    """Cancela una cita del cliente que está escribiendo.
    Úsala solo después de ver_mis_citas y de que el cliente confirme cuál quiere cancelar."""
    telefono = config["configurable"]["telefono"]
    try:
        api.cancelar_cita_de_cliente(telefono, id_cita)
    except api.ErrorAPI as e:
        return f"No se ha podido cancelar: {e}"
    return f"Cita {id_cita} cancelada."



load_dotenv()

embeddings = GoogleGenerativeAIEmbeddings(   # el MISMO modelo que al indexar
    model="gemini-embedding-001",
    google_api_key=os.getenv("API_GEMINI"),
)

base_vectorial = Chroma(          # abrimos la base que creó indexar.py
    collection_name="estudio",
    embedding_function=embeddings,
    persist_directory="./chroma_db",
)


@tool
def buscar_info_estudio(pregunta:str)->str:
    """Busca información del estudio: cuidados del tatuaje, señal, cancelaciones,
    edad mínima, preparación, retoques, higiene, formas de pago, precios...
    Úsala SIEMPRE que el cliente pregunte algo del estudio que no sea reservar o ver huecos."""
    trozos = base_vectorial.similarity_search(pregunta, k=3)   # los 3 trozos más parecidos
    
    if not trozos:
        return "No hay información sobre eso."

    resultado = []
    for trozo in trozos:
        resultado.append(f"[{trozo.metadata['seccion']}]\n{trozo.page_content}")
    
    return "\n\n".join(resultado)

    
TOOLS = [ver_huecos, reservar_cita, ver_mis_citas, cancelar_cita, buscar_info_estudio]