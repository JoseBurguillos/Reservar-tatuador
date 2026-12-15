from datetime import datetime, timedelta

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
def reservar_cita(nombre: str, fecha: str, hora: str, duracion_horas: int,
                  zona: str, tamano_cm: int, config: RunnableConfig,
                  descripcion: str | None = None) -> str:
    """Reserva una cita. Úsala solo cuando el cliente haya elegido una hora de las libres
    y tengas su nombre, la zona del cuerpo y el tamaño aproximado en cm.
    fecha: AAAA-MM-DD. hora: HH:MM. descripcion: opcional (si no sabe qué hacerse)."""
    telefono = config["configurable"]["telefono"]   # ← lo pone nuestro código, la IA no lo ve
    inicio = datetime.fromisoformat(f"{fecha}T{hora}")
    fin = inicio + timedelta(hours=duracion_horas)  # el fin lo calcula Python, no la IA
    try:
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
    return f"Cita reservada (id {cita['id']}), estado pendiente de confirmar por el tatuador."


TOOLS = [ver_huecos, reservar_cita]
