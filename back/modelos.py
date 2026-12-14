from pydantic import NaiveDatetime
from sqlmodel import Field, SQLModel


class Cliente(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    nombre: str
    telefono: str = Field(unique=True, index=True)  # así le reconoce el bot de WhatsApp
    email: str | None = None


class Cita(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    cliente_id: int = Field(foreign_key="cliente.id")
    inicio: NaiveDatetime  # fecha y hora local del estudio, sin zona horaria
    fin: NaiveDatetime
    descripcion: str | None = None
    zona: str
    tamano_cm: int
    imagen: str | None = None
    estado: str = "pendiente"  # pendiente, confirmada, cancelada o completada
    presupuesto: float | None = None
   
    
class CitaNueva(SQLModel):
    """Lo que llega en el JSON. Sin table=True: no es tabla, solo valida y convierte."""
    nombre: str
    telefono: str
    inicio: NaiveDatetime
    fin: NaiveDatetime
    descripcion: str | None = None
    zona: str
    tamano_cm: int
    
    
