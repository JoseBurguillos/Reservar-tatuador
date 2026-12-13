from pathlib import Path

from sqlmodel import SQLModel, create_engine

import modelos

# En tu PC: SQLite, un archivo junto a este. Al publicarlo, aquí irá la dirección de PostgreSQL.
RUTA_DB = Path(__file__).parent / "tatuador.db"
URL_DB = f"sqlite:///{RUTA_DB}"

engine = create_engine(URL_DB) #Le decimos a que base de datos conectarse


def crear_tablas() -> None:
    """Crea todas las tablas que no existan todavía."""
    SQLModel.metadata.create_all(engine) #ada clase con table=True se apunta sola en esa lista


if __name__ == "__main__":
    crear_tablas()
    print(f"Base de datos lista en: {RUTA_DB}")