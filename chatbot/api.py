import requests

API = "http://127.0.0.1:8000"

def _comprobar(respuesta: requests.Response):
    """Si la API responde con error, lanza ErrorAPI con el "detail" que manda FastAPI."""
    if not respuesta.ok:
        try:
            detalle = respuesta.json()["detail"]
        except Exception:
            detalle = f"Error {respuesta.status_code}"
        raise detalle
    return respuesta.json()

def ver_huecos(fecha: str, duracion_horas: int) -> list[str]:
    """GET /huecos → lista de horas de inicio libres."""
    r = requests.get(f"{API}/huecos", params={"fecha": fecha, "duracion_horas": duracion_horas})
    return _comprobar(r)


def crear_cita(datos: dict) -> dict:
    """POST /citas → la cita creada."""
    r = requests.post(f"{API}/citas", json=datos)
    return _comprobar(r)


def ver_citas() -> list[dict]:
    """GET /citas → todas las citas."""
    r = requests.get(f"{API}/citas")
    return _comprobar(r)


def cancelar_cita(id_cita: int) -> dict:
    """PATCH /citas/7/cancelar → la cita cancelada."""
    r = requests.patch(f"{API}/citas/{id_cita}/cancelar")
    return _comprobar(r)