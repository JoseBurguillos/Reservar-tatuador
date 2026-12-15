import os

import requests
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("WHATSAPP_TOKEN")
PHONE_ID = os.getenv("WHATSAPP_PHONE_ID")
URL = f"https://graph.facebook.com/v25.0/{PHONE_ID}/messages" #Le decimos a meta que desde el numero ... Envia el mensaje

def enviar_mensaje(telefono: str, texto: str) -> None:
    """Envía un mensaje de texto por WhatsApp. telefono: "34600111222" (sin + ni espacios)."""
    respuesta = requests.post(
        URL,
        headers={"Authorization": f"Bearer {TOKEN}"},   # el token, como una contraseña
        json={
            "messaging_product": "whatsapp",
            "to": telefono,
            "type": "text",
            "text": {"body": texto},
        },
        timeout=15,
    )
    
    if respuesta.ok:
        print("Mensaje enviado a", telefono)
    else:
        print("Error al enviar:", respuesta.text)   




if __name__ == "__main__":
    enviar_mensaje("34610369613", "Hola, soy el bot del estudio de tatuaje")