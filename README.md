# Reservar tatuador

App de citas para un estudio de tatuaje. El cliente puede reservar **desde la web** o **hablando por WhatsApp con un bot con IA**, y las dos vías usan la misma API.

El estudio abre de lunes a viernes, de 9:00 a 14:00 y de 17:00 a 20:00. La API solo deja reservar en esas horas y sin solaparse con otras citas.

<!-- Demo: aquí irá el vídeo -->

## Qué se puede hacer

**Cliente (web)**
- Entra sin contraseña: le llega un código de 6 cifras por WhatsApp.
- Ve los huecos libres, reserva y sube una foto del diseño.
- Ve sus citas, acepta o rechaza el presupuesto y cancela.

**Cliente (WhatsApp)**
- Habla con el bot en lenguaje natural: «¿tienes hueco el jueves por la tarde para un nombre en la muñeca?».
- El bot consulta los huecos, reserva, enseña y cancela sus citas, y recibe fotos del diseño.
- Contesta dudas del estudio (cuidados, señal, edad…) con RAG sobre un documento del estudio.
- Acepta o rechaza el presupuesto **pulsando un botón**, sin escribir.

**Tatuador (panel web)**
- Ve todas las citas, envía o corrige el presupuesto y cancela.

### Vida de una cita

```
pendiente ──(el tatuador pone precio)──▶ presupuestada ──(el cliente acepta)──▶ confirmada
                                                       └─(el cliente rechaza)─▶ cancelada
```

El presupuesto llega al cliente por WhatsApp con los botones «Aceptar» y «Rechazar». Si los botones no se pueden enviar, llega un texto que le lleva a «Mis citas» en la web.

## Cómo está hecho

```mermaid
flowchart LR
    W[Web Angular<br/>:4200] -- JWT --> API
    C((Cliente<br/>WhatsApp)) <--> V[Vonage]
    V -- webhook firmado --> B[Bot<br/>Gemini + LangGraph<br/>:8001]
    B -- X-Clave --> API[API FastAPI<br/>:8000]
    API -- avisos --> B
    API --> DB[(SQLite)]
    B --> RAG[(Chroma<br/>info del estudio)]
```

| Parte | Tecnología |
|---|---|
| `back/` | FastAPI, SQLModel, SQLite, JWT (PyJWT), bcrypt |
| `front/` | Angular 21 con signals |
| `chatbot/` | LangGraph, Gemini (`langchain-google-genai`), Chroma para el RAG y la API de mensajes de Vonage para WhatsApp |

**La IA interpreta, Python decide.** El modelo entiende lo que pide el cliente y elige qué herramienta usar (`ver_huecos`, `reservar_cita`, `ver_mis_citas`, `cancelar_cita` o `buscar_info_estudio`). Las reglas (horario, solapes, de quién es cada cita) las comprueba siempre la API.

## Seguridad

- **Un endpoint por cada tipo de usuario** (mínimo privilegio): el bot entra con una clave compartida (`X-Clave`), el cliente con su token y el tatuador con el suyo. Encima de cada endpoint hay un comentario `# 👤 Quién entra:`.
- **El teléfono nunca lo elige nadie a mano.** En la web sale del token. En WhatsApp sale del remitente del mensaje, nunca de lo que diga la IA ni del id de un botón.
- **Login del cliente sin contraseña**: código de un solo uso por WhatsApp, con caducidad, límite de intentos y espera entre envíos.
- **Webhook protegido**: solo acepta mensajes con la firma de Vonage.
- **Un botón viejo no acepta un precio nuevo**: el id del botón lleva la cita y el precio (`aceptar_12_90.00`), y la API devuelve 409 si el tatuador lo ha cambiado.
- Secretos en `.env`, comparados con `secrets.compare_digest`. Las fotos se guardan con nombre aleatorio y no se suben a git.

## Arrancarlo en local

Hace falta Python 3.12 o superior, Node 20.19 o superior, una clave de la API de Gemini y una cuenta de Vonage con el sandbox de WhatsApp. ngrok solo hace falta para recibir mensajes de WhatsApp.

### 1. Variables de entorno

Cada parte de Python tiene su propio `.env`.

`back/.env`
```
JWT_SECRETO=
TATUADOR_EMAIL=
TATUADOR_CONTRASENA=
CLAVE_NOTIFICAR=        # la misma en back y chatbot
```

`chatbot/.env`
```
API_GEMINI=
CLAVE_NOTIFICAR=
VONAGE_API_KEY=
VONAGE_API_SECRET=
VONAGE_WHATSAPP_FROM=   # el número del sandbox
VONAGE_SIGNATURE_SECRET=
```

### 2. Instalar

```powershell
# back
cd back
python -m venv .venv; .venv\Scripts\activate
pip install -r requirements.txt
python database.py          # crea tatuador.db

# chatbot
cd ..\chatbot
python -m venv .venv; .venv\Scripts\activate
pip install -r requirements.txt
python indexar.py           # crea la base del RAG a partir de conocimiento/estudio.md

# front
cd ..\front
npm install
```

### 3. Arrancar (una terminal para cada parte)

```powershell
cd back;    .venv\Scripts\activate; uvicorn main:app --reload
cd chatbot; .venv\Scripts\activate; uvicorn servidor:app --port 8001 --reload
cd front;   npm start
ngrok http 127.0.0.1:8001   # pon esta URL + /webhook como webhook de entrada en el sandbox de Vonage
```

- Web: http://localhost:4200
- Documentación de la API: http://localhost:8000/docs

## Estructura

```
back/
  main.py        endpoints
  modelos.py     tablas y datos de entrada
  reglas.py      horario, solapes y huecos libres
  seguridad.py   tokens, claves y códigos por WhatsApp
chatbot/
  servidor.py    webhook de WhatsApp y avisos del back
  agente.py      el grafo de LangGraph y el prompt
  tools.py       las herramientas que usa la IA
  api.py         las llamadas del bot a la API
  whatsapp.py    enviar mensajes y botones con Vonage
  indexar.py     prepara el RAG
front/src/app/
  pages/         inicio, login, reservar, mis-citas, panel
  services/      llamadas a la API
```

## Próximos pasos

- Que el tatuador cree citas desde el panel.
- Notas de voz en el bot.
- Recordatorio por WhatsApp 24 horas antes.
- Despliegue.
