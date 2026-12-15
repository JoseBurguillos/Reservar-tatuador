import os

from fastapi import Request
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import PlainTextResponse

load_dotenv()

VERIFY_TOKEN = os.getenv("WHATSAPP_VERIFY_TOKEN")

app = FastAPI(title="Bot de WhatsApp del tatuador")


@app.get("/webhook")
def verificar(
    modo: str = Query(alias="hub.mode"),
    token: str = Query(alias="hub.verify_token"),
    challenge: str = Query(alias="hub.challenge"),
):
    """Meta llama aquí UNA vez para comprobar que el servidor es nuestro."""
    if modo == "subscribe" and token == VERIFY_TOKEN:
        return PlainTextResponse(challenge)   # le devolvemos su número → verificado
    raise HTTPException(status_code=403, detail="Token incorrecto")


@app.post("/webhook")
async def recibir(request: Request):
    """Meta llama aquí cada vez que pasa algo: un mensaje nuevo, un "entregado", un "leído"..."""
    datos = await request.json() #es lo que llega cuando hay algun cambio

    valor = datos["entry"][0]["changes"][0]["value"] #bajamos por las capas del JSON hasta la parte útil
    if "messages" not in valor:
        return {"ok": True}          # no es un mensaje (es un "entregado" o "leído") → lo ignoramos

    mensaje = valor["messages"][0]
    telefono = mensaje["from"]       #quién escribe
    if mensaje["type"] == "text":
        texto = mensaje["text"]["body"]
        print(f"Mensaje de {telefono}: {texto}")
    else:
        print(f"Mensaje de {telefono} de tipo {mensaje['type']} (aún no lo entendemos)")

    return {"ok": True}              # siempre respondemos 200 para que Meta no lo reenvíe




