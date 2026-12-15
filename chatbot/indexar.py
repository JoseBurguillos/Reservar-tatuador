import hashlib                       # IDs SHA-256 (evitar duplicados)
import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_text_splitters import MarkdownHeaderTextSplitter

load_dotenv() 

embeddings = GoogleGenerativeAIEmbeddings(
    model="gemini-embedding-001",
    google_api_key=os.getenv("API_GEMINI"),
)

splitter = MarkdownHeaderTextSplitter(headers_to_split_on=[("##", "seccion")])

texto = Path("conocimiento/estudio.md").read_text(encoding="utf-8")  # leemos el contenido del archivo

trozos = []
for doc in splitter.split_text(texto):
    if "seccion" in doc.metadata:       # el título "# ..." del archivo no aporta nada
        trozos.append(doc)

ids = []  # un ID por trozo para guardarlos en Chroma

for trozo in trozos:
    texto_id = f"{trozo.metadata['seccion']}{trozo.page_content}"  # sección + contenido: mismo texto = mismo ID
    textobyte = texto_id.encode("utf-8")                            # pasamos el texto a bytes
    identificador = hashlib.sha256(textobyte).hexdigest()           # lo hasheamos y sacamos el ID
    ids.append(identificador)

base_vectorial = Chroma(  # si ya existe en disco la abre; si no, la crea
    collection_name="estudio",
    embedding_function=embeddings,
    persist_directory="./chroma_db",
)

base_vectorial.add_documents(  # con el mismo ID se sobrescribe en vez de duplicarse
    documents=trozos,
    ids=ids,
)

datos = base_vectorial.get()  # lo que hay guardado
print("Guardados en Chroma:", len(datos["ids"]))
