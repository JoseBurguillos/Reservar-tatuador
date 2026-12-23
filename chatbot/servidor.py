import os
import json
import secrets
import base64
import hashlib

import jwt
from dotenv import load_dotenv
from fastapi import BackgroundTasks, Depends, FastAPI, Header, HTTPException, Request
from pydantic import BaseModel

from langchain_core.messages import HumanMessage

from agente import agente
from whatsapp import enviar_mensaje, enviar_botones, descargar_foto
import api

load_dotenv()

CLAVE_NOTIFICAR = os.getenv("CLAVE_NOTIFICAR")
SECRETO_FIRMA = os.getenv("VONAGE_SIGNATURE_SECRET")   # con esto firma Vonage cada mensaje

app = FastAPI(title="Bot de WhatsApp del tatuador")


async def solo_vonage(request: Request):
    """Portero del webhook: solo pasa si el mensaje viene firmado por Vonage. Si no, 401."""
    if not SECRETO_FIRMA:                        # sin secreto no se puede comprobar nada → no pasa nadie
        print("⚠️ Falta VONAGE_SIGNATURE_SECRET en chatbot/.env")
        raise HTTPException(status_code=401, detail="Firma incorrecta")

    token = request.headers.get("Authorization", "").removeprefix("Bearer ")
    try:
        # 1. ¿Lo ha firmado Vonage? (leeway: 60 segundos de margen si los relojes no van iguales)
        firma = jwt.decode(token, SECRETO_FIRMA, algorithms=["HS256"], leeway=60)
    except jwt.InvalidTokenError:
        print("Mensaje rechazado: la firma no es de Vonage")
        raise HTTPException(status_code=401, detail="Firma incorrecta")

    # 2. ¿Es el mismo mensaje que firmó? Así no vale copiar una firma buena y cambiar el texto
    huella = hashlib.sha256(await request.body()).hexdigest()
    if not secrets.compare_digest(huella, str(firma.get("payload_hash", "")).lower()):
        print("Mensaje rechazado: el contenido no es el que firmó Vonage")
        raise HTTPException(status_code=401, detail="Firma incorrecta")


@app.post("/webhook", dependencies=[Depends(solo_vonage)])   # 🔒 solo Vonage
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
            texto = "Te mando una foto del diseño que quiero."
            pie = datos["image"].get("caption")     # lo que ha escrito debajo de la foto, si ha escrito algo
            if pie:
                texto = f"{texto} {pie}"
            tareas.add_task(responder, telefono, texto, foto)
    elif datos.get("message_type") == "audio":
        print(f"Audio de {telefono}")
        audio = descargar_foto(datos["audio"]["url"])   # vale para cualquier archivo, no solo fotos
        if audio:
            tareas.add_task(responder, telefono, "Te mando una nota de voz. Contesta a lo que digo en ella.", None, audio)
    elif datos.get("message_type") == "reply":
        # Ha pulsado un botón: {"reply": {"id": "aceptar_9_60.00", "title": "Aceptar"}}. No pasa por la IA.
        reply = datos.get("reply")
        id_boton = reply.get("id") if isinstance(reply, dict) else None
        print(f"Botón de {telefono}: {id_boton}")
        tareas.add_task(contestar_boton, telefono, id_boton)   # el teléfono, del remitente; nunca del id
    else:
        print(f"Mensaje de {telefono} de tipo {datos.get('message_type')} (aún no lo entendemos)")
        print(json.dumps(datos, indent=2, ensure_ascii=False))   # el JSON entero, para aprender su formato

    return {"ok": True}            # siempre 200, para que Vonage no lo reenvíe


def responder(telefono: str, texto: str, foto: bytes | None = None,audio: bytes | None = None):
    """Pasa el mensaje (y la foto, si hay) al agente y envía su respuesta por WhatsApp."""
    config = {"configurable": {"thread_id": telefono, "telefono": telefono}}

    if foto:
        foto_b64 = base64.b64encode(foto).decode()
        mensaje = HumanMessage(content=[
            {"type": "text", "text": texto},
            {"type": "image_url", "image_url": f"data:image/jpeg;base64,{foto_b64}"},
        ])
    elif audio:
        audio_b64 = base64.b64encode(audio).decode()
        mensaje = HumanMessage(content=[
            {"type": "text", "text": texto},
            {"type": "audio", "base64": audio_b64, "mime_type": "audio/ogg"},
        ])
    else:
        mensaje = HumanMessage(texto)


    try:
        resultado = agente.invoke({"messages": [mensaje]}, config)
        respuesta = resultado["messages"][-1].text
    except Exception as e:
        print("Error del agente:", e)
        respuesta = "Ahora mismo no puedo atenderte, inténtalo en un rato 🙏"

    # A veces Gemini contesta en blanco. Vonage no deja mandar un WhatsApp vacío, así que ponemos uno de recambio.
    if not respuesta or not respuesta.strip():
        print(f"La IA ha contestado en blanco a {telefono}")
        respuesta = "Perdona, no te he entendido bien, ¿me lo repites?"
    enviar_mensaje(telefono, respuesta)

class Aviso(BaseModel):
    """Lo que nos manda el backend: a quién y qué decirle."""
    telefono: str
    mensaje: str


@app.post("/notificar")
def notificar(aviso: Aviso, clave: str | None = Header(default=None, alias="X-Clave")):
    """El backend nos pide enviar un WhatsApp a un cliente (por ejemplo, al confirmar su cita)."""
    if not clave or not CLAVE_NOTIFICAR or not secrets.compare_digest(clave, CLAVE_NOTIFICAR):
        raise HTTPException(status_code=401, detail="Clave incorrecta")
    # Si Vonage lo rechaza, se lo decimos al back: así no da por enviado un recordatorio que no ha salido
    if not enviar_mensaje(aviso.telefono, aviso.mensaje):
        raise HTTPException(status_code=502, detail="Vonage no ha aceptado el mensaje")
    return {"ok": True}


class AvisoPresupuesto(BaseModel):
    """Lo que manda el backend al poner precio a una cita."""
    telefono: str
    id_cita: int
    precio: float
    mensaje: str        # "¡Hola Ana! El presupuesto de tu cita del 03/02 a las 10:00 es de 90 €."


@app.post("/notificar-presupuesto")
def notificar_presupuesto(aviso: AvisoPresupuesto, clave: str | None = Header(default=None, alias="X-Clave")):
    """Manda el presupuesto con los botones Aceptar / Rechazar. Si no salen, manda texto que lleva a la web."""
    if not clave or not CLAVE_NOTIFICAR or not secrets.compare_digest(clave, CLAVE_NOTIFICAR):
        raise HTTPException(status_code=401, detail="Clave incorrecta")

    # El precio va en el id para que un botón viejo no acepte un precio nuevo: "aceptar_12_90.50"
    precio = f"{aviso.precio:.2f}"
    botones = [
        (f"aceptar_{aviso.id_cita}_{precio}", "Aceptar"),
        (f"rechazar_{aviso.id_cita}_{precio}", "Rechazar"),
    ]
    if enviar_botones(aviso.telefono, aviso.mensaje + "\n¿Lo aceptas?", botones):
        return {"ok": True, "botones": True}

    # Plan B: el texto de siempre, con el camino a «Mis citas»
    enviar_mensaje(aviso.telefono, aviso.mensaje + "\nEntra en la web, en «Mis citas», para aceptarlo o rechazarlo.")
    return {"ok": True, "botones": False}


def leer_id_boton(id_boton: str) -> tuple[str, int, float] | None:
    """Convierte "aceptar_12_90.50" en ("aceptar", 12, 90.5). Si el id no es nuestro, devuelve None.
    Ojo: el id solo dice QUÉ cita y QUÉ precio; el teléfono nunca sale de aquí."""
    partes = str(id_boton).split("_")
    if len(partes) != 3:
        return None
    accion, id_texto, precio_texto = partes
    if accion not in ("aceptar", "rechazar") or not id_texto.isdigit():
        return None
    try:
        precio = float(precio_texto)
    except ValueError:
        return None
    if not precio >= 0:            # también descarta "nan"
        return None
    return accion, int(id_texto), precio


def contestar_boton(telefono: str, id_boton: str):
    """El cliente ha pulsado un botón: llamamos a la API y le contamos el resultado. Sin IA.
    telefono: el remitente del mensaje (datos["from"])."""
    leido = leer_id_boton(id_boton)
    if leido is None:
        print(f"Botón desconocido de {telefono}: {id_boton!r}")
        enviar_mensaje(telefono, "No he entendido ese botón. Puedes ver tus citas en la web, en «Mis citas».")
        return
    accion, id_cita, precio = leido

    try:
        if accion == "aceptar":
            api.aceptar_presupuesto(telefono, id_cita, precio)
            texto = "Cita confirmada ✅ ¡Te esperamos!"
        else:
            api.rechazar_presupuesto(telefono, id_cita, precio)
            texto = "Cita cancelada. Si quieres otra fecha o diseño, escríbeme cuando quieras."
    except api.ErrorAPI as e:
        texto = explicar_error(str(e))
    except Exception as e:         # la API apagada, un timeout…
        print("Error al contestar el botón:", e)
        texto = "Ahora mismo no puedo procesarlo, inténtalo en un rato 🙏"
    enviar_mensaje(telefono, texto)


def explicar_error(detalle: str) -> str:
    """Traduce el "detail" de la API a algo claro para el cliente."""
    if "no tiene presupuesto pendiente" in detalle:
        # Pulsó dos veces, ya contestó en la web o el tatuador la canceló
        if "confirmada" in detalle:
            return "Ese presupuesto ya está contestado: tu cita está confirmada ✅"
        if "cancelada" in detalle:
            return "Ese presupuesto ya está contestado: la cita está cancelada."
        return "Ese presupuesto ya no está pendiente. Mira tus citas en la web, en «Mis citas»."
    if "precio ha cambiado" in detalle:
        return f"{detalle}. Te he mandado el presupuesto nuevo: contesta en ese mensaje o en «Mis citas»."
    if "No tienes ninguna cita" in detalle:
        return "No encuentro esa cita con tu número."
    return f"No he podido hacerlo: {detalle}"
