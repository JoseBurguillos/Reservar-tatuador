# Reservar tatuador

App de citas para un estudio de tatuaje. El cliente puede reservar **desde la web** o **hablando por WhatsApp con un bot con IA**, y las dos vías usan la misma API.

El estudio abre de lunes a viernes, de 9:00 a 14:00 y de 17:00 a 20:00, y cierra los festivos nacionales. La API solo deja reservar en esas horas y sin solaparse con otras citas.

<!-- Demo: aquí irá el vídeo -->

**Índice:** [Qué se puede hacer](#qué-se-puede-hacer) · [Cómo está hecho](#cómo-está-hecho) · [Seguridad](#seguridad) · [Arrancarlo en local](#arrancarlo-en-local) · [Estructura](#estructura) · [Limitaciones](#limitaciones-conocidas) · [Próximos pasos](#próximos-pasos)

## Qué se puede hacer

**Cliente (web)**
- Entra sin contraseña: le llega un código de 6 cifras por WhatsApp.
- Ve los huecos libres, reserva y sube una foto del diseño.
- Ve sus citas, acepta o rechaza el presupuesto y cancela.

**Cliente (WhatsApp)**
- Habla con el bot en lenguaje natural, escribiendo o con **notas de voz**: «¿tienes hueco el jueves por la tarde para un nombre en la muñeca?». El bot siempre contesta por escrito.
- El bot consulta los huecos, reserva, enseña y cancela sus citas, y recibe fotos del diseño.
- Contesta dudas del estudio (cuidados, señal, edad…) con RAG sobre un documento del estudio.
- Acepta o rechaza el presupuesto **pulsando un botón**, sin escribir.

**Tatuador (panel web)**
- Ve todas las citas, envía o corrige el presupuesto y cancela.
- Apunta citas de quien llama o va al estudio. Entran ya confirmadas y el cliente recibe un WhatsApp con el día y la hora.

**Automático**
- **Recordatorio por WhatsApp** el día antes: cada 30 minutos la API busca las citas confirmadas que empiezan en menos de 24 horas y avisa al cliente una sola vez.
- Avisos al cliente cuando el tatuador le manda el presupuesto o le cancela la cita.

### Vida de una cita

```
pendiente ──(el tatuador pone precio)──▶ presupuestada ──(el cliente acepta)──▶ confirmada
                                                       └─(el cliente rechaza)─▶ cancelada
```

Cuando una cita confirmada está a menos de 24 horas, el cliente recibe el recordatorio.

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

> **Vonage también hace falta para la web.** El cliente entra con un código que le llega por WhatsApp, así que sin Vonage solo se puede usar el panel del tatuador (correo y contraseña del `.env`). En el sandbox, da de alta antes el móvil con el que vayas a probar.

```powershell
git clone https://github.com/JoseBurguillos/Reservar-tatuador.git
cd Reservar-tatuador
```

### 1. Variables de entorno

Cada parte de Python tiene su propio `.env`. Créalos a mano: no se suben a git.

`JWT_SECRETO` y `CLAVE_NOTIFICAR` son claves largas que te inventas tú. Para sacar una, ejecuta esto (una vez para cada clave):

```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

`back/.env`
```
JWT_SECRETO=            # clave inventada: firma las sesiones de la web
TATUADOR_EMAIL=         # con estos dos entra el tatuador al panel
TATUADOR_CONTRASENA=
CLAVE_NOTIFICAR=        # clave inventada: la misma en back y chatbot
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

El proyecto tiene tres carpetas. Cada una es un programa distinto que se arranca por separado:

| Carpeta | En una frase |
|---|---|
| `back/` | El **cerebro con las reglas**: guarda las citas y decide qué se puede y qué no. |
| `front/` | La **página web** que ven el cliente y el tatuador. |
| `chatbot/` | El **bot de WhatsApp**: entiende lo que escribe o dice el cliente y se lo pide al back. |

La web y el bot no se hablan entre ellos: los dos le piden las cosas al back. Así las reglas están en un solo sitio y da igual por dónde reserve el cliente.

### `back/`: la API

Es el único que toca la base de datos. Recibe peticiones de la web y del bot, comprueba que quien pide tiene permiso y que la cita cumple las reglas, y contesta.

| Archivo | Qué hace |
|---|---|
| `main.py` | Todos los endpoints (las "puertas" de la API): reservar, ver huecos, login, panel del tatuador… Encima de cada uno pone quién puede entrar. También tiene la tarea que manda los recordatorios cada 30 minutos. |
| `modelos.py` | Cómo es una cita y un cliente: qué datos tienen y cuáles son obligatorios. |
| `reglas.py` | Las reglas del estudio: si una hora está dentro del horario, si se solapa con otra cita y qué huecos quedan libres un día. |
| `seguridad.py` | Quién eres: crea y comprueba los tokens de sesión, la clave del bot y los códigos de 6 cifras que llegan por WhatsApp. |
| `database.py` | Crea la base de datos `tatuador.db` (SQLite, un solo archivo) y le añade las columnas nuevas si la base es de una versión anterior. |
| `imagenes/` | Las fotos de los diseños que suben los clientes, con nombre aleatorio. No se sube a git. |

### `front/`: la web

Una aplicación de Angular. No guarda nada importante: todo lo pide al back.

| Carpeta o archivo (en `src/app/`) | Qué hace |
|---|---|
| `pages/` | Las pantallas: `inicio`, `login`, `reservar`, `mis-citas` (cliente) y `panel` (tatuador). |
| `services/` | Las llamadas al back: `auth.service.ts` para entrar y salir, `citas.service.ts` para todo lo de las citas. |
| `models/` | La forma de una cita en TypeScript, igual que en el back. |
| `auth.ts` | Los "porteros" de las páginas (a `/panel` solo entra el tatuador) y el que añade el token a cada petición. Solo esconden pantallas: la seguridad de verdad está en el back. |
| `app.routes.ts` | Qué pantalla se ve en cada dirección (`/reservar`, `/mis-citas`…). |
| `tatuar.ts` | Animación de los dibujos, que se trazan como si los hiciera la aguja. |

### `chatbot/`: el bot de WhatsApp

El recorrido de un mensaje es: **WhatsApp → Vonage → `servidor.py` → `agente.py` (Gemini) → `tools.py` → `api.py` → back**, y la respuesta vuelve por `whatsapp.py`.

| Archivo o carpeta | Qué hace |
|---|---|
| `servidor.py` | La puerta de entrada. Recibe los mensajes de Vonage (texto, fotos, notas de voz y botones), comprueba que vienen firmados por Vonage y se los pasa al agente. También recibe los avisos del back, como el presupuesto, y los manda por WhatsApp. |
| `agente.py` | La IA. Le da a Gemini las instrucciones, la fecha de hoy y si ya conoce al cliente, y recuerda la conversación de cada número. |
| `tools.py` | Lo que la IA puede hacer: ver huecos, reservar, ver y cancelar citas, y buscar información del estudio. El número del cliente lo pone siempre el código, nunca la IA. |
| `api.py` | Las llamadas del bot al back, identificándose con su clave. |
| `whatsapp.py` | Enviar mensajes y botones por Vonage y descargar las fotos y audios que manda el cliente. |
| `indexar.py` | Se ejecuta a mano. Prepara el RAG: trocea `conocimiento/estudio.md` y lo guarda en `chroma_db/` para que el bot pueda buscar ahí sus respuestas. |
| `conocimiento/` | La información del estudio en texto normal: horario, señal, cancelaciones, cuidados… Si la cambias, vuelve a ejecutar `indexar.py`. |
| `chroma_db/` | La base de datos de búsqueda que crea `indexar.py`. No se sube a git: se genera en cada equipo. |

## Limitaciones conocidas

- **El bot olvida las conversaciones al reiniciarse.** La memoria de cada chat está en RAM (`MemorySaver`). Las citas no se pierden, porque están en la base de datos.
- **Sandbox de Vonage.** Solo pueden escribir al bot los números dados de alta en el sandbox. En WhatsApp real, los mensajes que empieza el estudio (como el recordatorio) tienen que usar una plantilla aprobada por Meta.
- **Las fotos pendientes también están en RAM.** Si el bot se reinicia entre que llega la foto y se hace la reserva, la foto se pierde.

## Próximos pasos

- Vídeo de demostración.
