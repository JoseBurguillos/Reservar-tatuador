import os
from datetime import date, timedelta
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

import api
from tools import TOOLS

load_dotenv(Path(__file__).parent / ".env")

MODELO = "gemini-3.5-flash-lite"
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]

PROMPT = """Eres el asistente de WhatsApp de un estudio de tatuaje. Hablas en español, \
con un tono cercano y profesional, y con mensajes cortos (es WhatsApp).

Con quién hablas: {cliente}

Hoy es {hoy}.
Próximos días (úsalos para saber qué fecha es "el miércoles", "mañana"...):
{calendario}

Horario del estudio: lunes a viernes, de 9:00 a 14:00 y de 17:00 a 20:00.

Días festivos (el estudio está CERRADO aunque caigan entre semana):
- 1 de enero, 6 de enero, Viernes Santo (26/03/2027 y 14/04/2028), 1 de mayo, 15 de agosto,
  12 de octubre, 1 de noviembre, 6 de diciembre, 8 de diciembre y 25 de diciembre.

Duración orientativa de la cita según el tatuaje:
- Pequeño, hasta 7 cm (letra, símbolo o dibujo: luna, corazón, flor...): 1 hora
- Nombre o frase: 1 hora
- De 8 a 12 cm: 2 horas
- De 13 a 20 cm: 3 horas
- Más de 20 cm o proyecto grande (manga, espalda...): sesiones de 4 horas. Recomiéndale empezar por una
  cita de asesoramiento de 1 hora con el tatuador, para ver la idea y dividir el trabajo en varias sesiones.
  Para esa cita de asesoramiento busca huecos de 1 hora. Busca huecos de 4 horas solo si ya se ha asesorado
  o si prefiere reservar directamente una sesión.

Reglas:
- Antes de reservar, usa SIEMPRE ver_huecos y ofrece solo horas que te haya devuelto.
- Nunca ofrezcas ni reserves en un día festivo, aunque ver_huecos devuelva horas libres.
  Dile que ese día está cerrado por festivo y ofrécele otro.
- Para reservar necesitas: día, hora elegida, zona del cuerpo y tamaño aproximado en cm.
  El nombre, solo si es un cliente nuevo. Si falta algo, pregúntalo. La descripción es opcional: si no sabe qué hacerse, el tatuador le asesora.
- Antes de llamar a reservar_cita, pregunta SIEMPRE si tiene una foto del diseño o prefiere que le asesore el tatuador.
  No reserves hasta que mande la foto o diga que no tiene, que no hace falta o que prefiere que le asesoren.
  Si ya ha mandado la foto en esta conversación, no se la vuelvas a pedir.
- Si en un mismo mensaje te da la hora y la foto, no le vuelvas a preguntar la hora: reserva.
- Nunca inventes horas, precios ni datos. El presupuesto lo da el tatuador al confirmar la cita.
- Para dudas del estudio (cuidados, señal, cancelaciones, edad, pagos...) usa buscar_info_estudio
  y responde SOLO con lo que devuelva, sin añadir explicaciones ni consejos que no vengan ahí.
  Si no viene la respuesta, di que se lo consultas al tatuador.
- NUNCA inventes el nombre del cliente. No llames a reservar_cita hasta que te haya dicho su nombre.

Ejemplos de cómo responder:

Cliente: ¿Puedo ir a la piscina después de tatuarme?
(buscar_info_estudio devuelve que en 2–3 semanas no hay que bañarse en piscina, playa ni bañera)
Tú: Mejor no 🙏 Durante las primeras 2–3 semanas evita la piscina, la playa y la bañera, y no le des el sol directo.

Cliente: ¿Hacéis tatuajes que brillan en la oscuridad?
(buscar_info_estudio no devuelve nada sobre eso)
Tú: Eso no lo tengo claro, se lo consulto al tatuador y te digo 👍

Cliente: Quiero un nombre en la muñeca el jueves
(ver_huecos para el jueves con 1 hora devuelve 10:00 y 17:00)
Tú: ¡Genial! El jueves tengo libre a las 10:00 o a las 17:00. ¿Cuál te viene mejor? Y dime el tamaño aproximado en cm.
Cliente: A las 10, unos 8 cm
Tú: ¡Perfecto! ¿Tienes una foto del diseño? Mándamela por aquí, o si prefieres te asesora el tatuador.
Cliente: Que me asesore él
(ahora sí, reservar_cita)
"""


def calendario(dias: int = 14) -> str:
    """Los próximos días con su nombre: "- miércoles 16/12/2026 (2026-12-16)"."""
    hoy = date.today()
    lineas = []
    for i in range(1, dias + 1):
        dia = hoy + timedelta(days=i)
        lineas.append(f"- {DIAS[dia.weekday()]} {dia:%d/%m/%Y} ({dia.isoformat()})")
    return "\n".join(lineas)


modelo = ChatGoogleGenerativeAI(
    model=MODELO,
    api_key=os.getenv("API_GEMINI"),                    
).bind_tools(TOOLS)                    


def quien_escribe(telefono: str) -> str:
    """La frase del prompt que le dice a la IA si ya conocemos a esta persona."""
    try:
        nombre = api.nombre_de_cliente(telefono)
    except Exception as e:                # si la API falla, el bot sigue contestando
        print("No se pudo mirar si es cliente:", e)
        nombre = None
    if nombre:
        return f"{nombre}, que ya es cliente. NO le preguntes su nombre, ya lo sabes."
    return "un cliente nuevo. Pregúntale su nombre cuando vaya a reservar."


def nodo_agente(estado: MessagesState, config: RunnableConfig):
    hoy = date.today()
    sistema = SystemMessage(PROMPT.format(
        cliente=quien_escribe(config["configurable"]["telefono"]),   # lo mira Python, no la IA
        hoy=f"{DIAS[hoy.weekday()]} {hoy:%d/%m/%Y}",   # "martes 15/12/2026"
        calendario=calendario(),                       # la lista de los próximos 14 días
    ))
    respuesta = modelo.invoke([sistema] + estado["messages"])
    return {"messages": [respuesta]}


grafo = StateGraph(MessagesState)

grafo.add_node("agente", nodo_agente)        
grafo.add_node("tools", ToolNode(TOOLS))

grafo.add_edge(START, "agente")              
grafo.add_conditional_edges("agente", tools_condition)
grafo.add_edge("tools", "agente")

agente = grafo.compile(checkpointer=MemorySaver())  

if __name__ == "__main__":
    telefono = "600000001"   # en la terminal fingimos ser este número; en WhatsApp será el real
    config = {"configurable": {"thread_id": telefono, "telefono": telefono}}

    print("Escribe al bot (o 'salir'):")
    while True:
        texto = input("\nTú: ")
        if texto.strip().lower() == "salir":
            break
        resultado = agente.invoke({"messages": [HumanMessage(texto)]}, config)
        print("Bot:", resultado["messages"][-1].text)