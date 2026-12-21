import os
import base64

from dotenv import load_dotenv
from fastapi import BackgroundTasks, FastAPI, Header, HTTPException, Request
from pydantic import BaseModel

from langchain_core.messages import HumanMessage

from agente import agente
from whatsapp import enviar_mensaje, descargar_foto
import api

load_dotenv()

CLAVE_NOTIFICAR = os.getenv("CLAVE_NOTIFICAR")

app = FastAPI(title="Bot de WhatsApp del tatuador")


@app.post("/webhook")
async def recibir(request: Request, tareas: BackgroundTasks):
    """Vonage llama aquí cada vez que un cliente escribe."""
    datos = await request.json()   # {"from": "34000000000", "message_type": "text", "text": "hola", ...}
    telefono = datos["from"]       # quién escribe (ya viene sin + ni espacios)

    if datos.get("message_type") == "text":
        texto = datos["text"]
        print(f"Mensaje de {telefono}: {texto}")
        tareas.add_task(responder, telefono, texto)   # contestamos después de decirle "OK" a Vonage
    elif datos.get("message_type") == "image":
        print(f"Foto de {telefono}")
        foto = descargar_foto(datos["image"]["url"])
        if foto:
            api.fotos_pendientes[telefono] = foto   # la guardamos hasta que haya cita
            tareas.add_task(responder, telefono, "Te mando una foto del diseño que quiero.", foto)
    else:
        print(f"Mensaje de {telefono} de tipo {datos.get('message_type')} (aún no lo entendemos)")

    return {"ok": True}            # siempre 200, para que Vonage no lo reenvíe


def responder(telefono: str, texto: str, foto: bytes | None = None):
    """Pasa el mensaje (y la foto, si hay) al agente y envía su respuesta por WhatsApp."""
    config = {"configurable": {"thread_id": telefono, "telefono": telefono}}

    if foto:
        foto_b64 = base64.b64encode(foto).decode()
        mensaje = HumanMessage(content=[
            {"type": "text", "text": texto},
            {"type": "image_url", "image_url": f"data:image/jpeg;base64,{foto_b64}"},
        ])
    else:
        mensaje = HumanMessage(texto)

    try:
        resultado = agente.invoke({"messages": [mensaje]}, config)
        respuesta = resultado["messages"][-1].text
    except Exception as e:
        print("Error del agente:", e)
        respuesta = "Ahora mismo no puedo atenderte, inténtalo en un rato 🙏"
    enviar_mensaje(telefono, respuesta)

class Aviso(BaseModel):
    """Lo que nos manda el backend: a quién y qué decirle."""
    telefono: str
    mensaje: str


@app.post("/notificar")
def notificar(aviso: Aviso, clave: str = Header(alias="X-Clave")):
    """El backend nos pide enviar un WhatsApp a un cliente (por ejemplo, al confirmar su cita)."""
    if clave != CLAVE_NOTIFICAR:
        raise HTTPException(status_code=401, detail="Clave incorrecta")
    enviar_mensaje(aviso.telefono, aviso.mensaje)
    return {"ok": True}
