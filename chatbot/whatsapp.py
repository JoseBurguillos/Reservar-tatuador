import os

import requests
from dotenv import load_dotenv

load_dotenv()

CLAVE = os.getenv("VONAGE_API_KEY")
SECRETO = os.getenv("VONAGE_API_SECRET")
DESDE = os.getenv("VONAGE_WHATSAPP_FROM")                   # el número del sandbox: "14157386102"
URL = "https://messages-sandbox.nexmo.com/v1/messages"       # la API de mensajes del sandbox de Vonage


def enviar_mensaje(telefono: str, texto: str) -> None:
    """Envía un WhatsApp con Vonage. telefono: "34000000000" (sin + ni espacios)."""
    respuesta = requests.post(
        URL,
        auth=(CLAVE, SECRETO),                               # usuario y contraseña de la API
        json={
            "from": DESDE,
            "to": telefono,
            "channel": "whatsapp",
            "message_type": "text",
            "text": texto,
        },
        timeout=15,
    )

    if respuesta.ok:
        print("Mensaje enviado a", telefono)
    else:
        print("Error al enviar:", respuesta.text)

def descargar_foto(url):
    respuesta = requests.get(url, auth=(CLAVE, SECRETO), timeout=15)
    print("Descarga:", respuesta.status_code, respuesta.headers.get("Content-Type"), len(respuesta.content), "bytes")
    if respuesta.ok:
        return respuesta.content   # los bytes de la imagen
    return None

if __name__ == "__main__":
    enviar_mensaje("34000000000", "Hola, soy el bot del estudio de tatuaje")
