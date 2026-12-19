from pathlib import Path

from sqlalchemy import inspect, text
from sqlmodel import SQLModel, create_engine

import modelos

# En tu PC: SQLite, un archivo junto a este. Al publicarlo, aquí irá la dirección de PostgreSQL.
RUTA_DB = Path(__file__).parent / "tatuador.db"
URL_DB = f"sqlite:///{RUTA_DB}"

engine = create_engine(URL_DB) #Le decimos a que base de datos conectarse


def crear_tablas() -> None:
    """Crea todas las tablas que no existan todavía."""
    SQLModel.metadata.create_all(engine) #ada clase con table=True se apunta sola en esa lista
    añadir_columnas_nuevas()


def añadir_columnas_nuevas() -> None:
    """create_all NO cambia tablas que ya existen. Si añadimos un campo a un modelo,
    hay que meter la columna a mano (es una "migración" en pequeño)."""
    columnas = [c["name"] for c in inspect(engine).get_columns("cliente")]
    with engine.begin() as conexion:
        if "contrasena_hash" not in columnas:
            conexion.execute(text("ALTER TABLE cliente ADD COLUMN contrasena_hash VARCHAR"))
        # email ya existía; le damos un índice único para que no haya dos cuentas con el mismo correo
        conexion.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS ix_cliente_email ON cliente (email)"))


if __name__ == "__main__":
    crear_tablas()
    print(f"Base de datos lista en: {RUTA_DB}")