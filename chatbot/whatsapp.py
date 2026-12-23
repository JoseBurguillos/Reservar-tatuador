import os

import requests
from dotenv import load_dotenv

load_dotenv()

CLAVE = os.getenv("VONAGE_API_KEY")
SECRETO = os.getenv("VONAGE_API_SECRET")
DESDE = os.getenv("VONAGE_WHATSAPP_FROM")                   # el número del sandbox: "14157386102"
URL = "https://messages-sandbox.nexmo.com/v1/messages"       # la API de mensajes del sandbox de Vonage


def enviar_mensaje(telefono: str, texto: str) -> bool:
    """Envía un WhatsApp con Vonage. telefono: "34000000000" (sin + ni espacios).
    Devuelve True si Vonage acepta el mensaje y False si no."""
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
        return True
    print("Error al enviar:", respuesta.text)
    return False

def enviar_botones(telefono: str, texto: str, botones: list[tuple[str, str]]) -> bool:
    """Envía un WhatsApp con botones de respuesta (mensaje interactivo de Vonage).
    botones: lista de (id, título), por ejemplo [("aceptar_12_90", "Aceptar")].
    Devuelve True si Vonage acepta el mensaje y False si no (así se puede mandar texto normal)."""
    # Límites de WhatsApp: como mucho 3 botones y títulos cortos. Mejor avisar aquí que fallar en Vonage.
    if not 1 <= len(botones) <= 3:
        print("Error: hacen falta entre 1 y 3 botones")
        return False

    lista = []
    for id_boton, titulo in botones:
        if len(titulo) > 20:
            print("Error: el título del botón pasa de 20 caracteres:", titulo)
            return False
        lista.append({"type": "reply", "reply": {"id": id_boton, "title": titulo}})

    # Formato de la guía oficial de Vonage "Working with WhatsApp Interactive Messages"
    respuesta = requests.post(
        URL,
        auth=(CLAVE, SECRETO),
        json={
            "from": DESDE,
            "to": telefono,
            "channel": "whatsapp",
            "message_type": "custom",
            "custom": {
                "type": "interactive",
                "interactive": {
                    "type": "button",
                    "body": {"text": texto},
                    "action": {"buttons": lista},
                },
            },
        },
        timeout=15,
    )

    if respuesta.ok:
        print("Botones enviados a", telefono)
        return True
    print("Error al enviar botones:", respuesta.status_code, respuesta.text)
    return False


def descargar_foto(url):
    respuesta = requests.get(url, auth=(CLAVE, SECRETO), timeout=15)
    print("Descarga:", respuesta.status_code, respuesta.headers.get("Content-Type"), len(respuesta.content), "bytes")
    if respuesta.ok:
        return respuesta.content   # los bytes de la imagen
    return None

if __name__ == "__main__":
    # Prueba a mano: pregunta el número para no dejar ninguno escrito en el código
    numero = input("¿A qué número lo envío? (con 34 delante, sin + ni espacios): ")
    enviar_mensaje(numero, "Hola, soy el bot del estudio de tatuaje")
