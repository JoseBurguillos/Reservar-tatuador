import os
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

API = "http://127.0.0.1:8000"
CABECERAS = {"X-Clave": os.getenv("CLAVE_NOTIFICAR")}   # el bot se identifica ante la API

# Fotos que han llegado por WhatsApp y aún no tienen cita: {telefono: bytes}
fotos_pendientes = {}


class ErrorAPI(Exception):
    """Error que devuelve nuestra API (cita ocupada, fuera de horario…)."""


def _comprobar(respuesta: requests.Response):
    """Si la API responde con error, lanza ErrorAPI con el "detail" que manda FastAPI."""
    if not respuesta.ok:
        try:
            detalle = respuesta.json()["detail"]
        except Exception:
            detalle = f"Error {respuesta.status_code}"
        raise ErrorAPI(detalle)
    return respuesta.json()

def ver_huecos(fecha: str, duracion_horas: int) -> list[str]:
    """GET /huecos → lista de horas de inicio libres."""
    r = requests.get(f"{API}/huecos", params={"fecha": fecha, "duracion_horas": duracion_horas})
    return _comprobar(r)


def nombre_de_cliente(telefono: str) -> str | None:
    """GET /clientes/600... → su nombre, o None si todavía no es cliente."""
    r = requests.get(f"{API}/clientes/{telefono}", headers=CABECERAS, timeout=15)
    return _comprobar(r)["nombre"]


def crear_cita(datos: dict) -> dict:
    """POST /citas → la cita creada."""
    r = requests.post(f"{API}/citas", json=datos, headers=CABECERAS)
    return _comprobar(r)


def citas_de_cliente(telefono: str) -> list[dict]:
    """GET /clientes/600.../citas → solo las citas de ese teléfono."""
    r = requests.get(f"{API}/clientes/{telefono}/citas", headers=CABECERAS)    
    return _comprobar(r)


def cancelar_cita_de_cliente(telefono: str, id_cita: int) -> dict:
    """PATCH /clientes/600.../citas/7/cancelar → solo si la cita es suya."""
    r = requests.patch(f"{API}/clientes/{telefono}/citas/{id_cita}/cancelar", headers=CABECERAS)
    return _comprobar(r)

def subir_imagen(id_cita: int, foto: bytes) -> dict:
    """POST /citas/{id}/imagen → la cita con su imagen."""
    r = requests.post(f"{API}/citas/{id_cita}/imagen", files={"archivo": ("diseno.jpg", foto, "image/jpeg")}, headers=CABECERAS)
    return _comprobar(r)

def aceptar_presupuesto(telefono: str, id_cita: int, precio: float) -> dict:
    """PATCH /clientes/600.../citas/7/aceptar?precio=90 → confirmada (si es suya y el precio no ha cambiado)."""
    r = requests.patch(f"{API}/clientes/{telefono}/citas/{id_cita}/aceptar",
                       params={"precio": precio}, headers=CABECERAS, timeout=15)
    return _comprobar(r)


def rechazar_presupuesto(telefono: str, id_cita: int, precio: float) -> dict:
    """PATCH /clientes/600.../citas/7/rechazar?precio=90 → cancelada (si es suya y el precio no ha cambiado)."""
    r = requests.patch(f"{API}/clientes/{telefono}/citas/{id_cita}/rechazar",
                       params={"precio": precio}, headers=CABECERAS, timeout=15)
    return _comprobar(r)
