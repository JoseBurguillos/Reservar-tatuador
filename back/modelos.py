from pydantic import NaiveDatetime
from sqlmodel import Field, SQLModel


class Cliente(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    nombre: str
    telefono: str = Field(unique=True, index=True)  # así le reconoce el bot de WhatsApp
    email: str | None = Field(default=None, unique=True, index=True)  # para entrar en la web
    contrasena_hash: str | None = None  # None = solo ha reservado por WhatsApp, aún sin cuenta web


class Cita(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    cliente_id: int = Field(foreign_key="cliente.id")
    inicio: NaiveDatetime  # fecha y hora local del estudio, sin zona horaria
    fin: NaiveDatetime
    descripcion: str | None = None
    zona: str
    tamano_cm: int
    imagen: str | None = None
    estado: str = "pendiente"  # pendiente → presupuestada → confirmada / cancelada (o completada)
    presupuesto: float | None = None
    aviso_enviado: bool = False  # True cuando ya le hemos mandado el recordatorio de 24 h

    
class CitaNueva(SQLModel):
    """Lo que llega en el JSON. Sin table=True: no es tabla, solo valida y convierte."""
    nombre: str
    telefono: str
    inicio: NaiveDatetime
    fin: NaiveDatetime
    descripcion: str | None = None
    zona: str
    tamano_cm: int


class CitaPanelNueva(CitaNueva):
    """La que apunta el tatuador desde el panel: lo mismo, y el precio si ya lo han hablado."""
    nombre: str = Field(min_length=2)
    zona: str = Field(min_length=1)
    tamano_cm: int = Field(ge=1)
    presupuesto: float | None = Field(default=None, ge=0)


class PedirCodigo(SQLModel):
    """Paso 1 del login del cliente: su móvil."""
    telefono: str = Field(min_length=9)


class CodigoWhatsApp(SQLModel):
    """Paso 2: el código que le ha llegado. El nombre solo hace falta la primera vez."""
    telefono: str = Field(min_length=9)
    codigo: str = Field(min_length=6, max_length=6)
    nombre: str | None = None


class Login(SQLModel):
    """Solo para el tatuador: correo y contraseña del .env."""
    email: str
    contrasena: str

