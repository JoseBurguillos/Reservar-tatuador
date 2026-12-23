from sqlmodel import Session, select
from datetime import date, datetime, time, timedelta

from modelos import Cita

# Horario partido del estudio
TRAMOS = [(time(9, 0), time(14, 0)), (time(17, 0), time(20, 0))]
DIAS_LABORABLES = {0, 1, 2, 3, 4}  # lunes (0) a viernes (4)

# Festivos nacionales. Si cambias algo aquí, cámbialo también en el prompt del bot (chatbot/agente.py)
FESTIVOS = {  # (mes, día): caen en la misma fecha todos los años
    (1, 1), (1, 6), (5, 1), (8, 15), (10, 12), (11, 1), (12, 6), (12, 8), (12, 25),
}
VIERNES_SANTO = {date(2027, 3, 26), date(2028, 4, 14)}  # cambia cada año: hay que ir añadiéndolo


def es_festivo(dia: date) -> bool:
    """True si ese día el estudio cierra por festivo."""
    return (dia.month, dia.day) in FESTIVOS or dia in VIERNES_SANTO


def dentro_de_horario(inicio: datetime, fin: datetime) -> bool:
    """True si la cita cabe entera en UNO de los tramos del horario."""
    if fin <= inicio:
        return False  # una cita no puede acabar antes de empezar
    if inicio.date() != fin.date():
        return False  # no puede pasar de un día a otro
    if inicio.weekday() not in DIAS_LABORABLES:
        return False  # fin de semana
    if es_festivo(inicio.date()):
        return False  # festivo
    if inicio < datetime.now():
        return False  # no se puede reservar en el pasado

    # Tiene que caber entera en la mañana O entera en la tarde
    for apertura, cierre in TRAMOS:
        if apertura <= inicio.time() and fin.time() <= cierre:
            return True
    return False

def hay_solape(sesion: Session, inicio: datetime, fin: datetime) -> bool:
    """True si ya hay una cita (no cancelada) que se pisa con ese hueco."""
    consulta = select(Cita).where(
        Cita.inicio < fin,
        Cita.fin > inicio,
        Cita.estado != "cancelada",
    )
    return sesion.exec(consulta).first() is not None

def huecos_libres(sesion: Session, dia: date, duracion_horas: int) -> list[datetime]:
    """Horas de inicio en las que cabe una cita de esa duración ese día."""
    huecos = []
    inicio = datetime.combine(dia, time(9, 0))   # empezamos a probar a las 9:00
    ultima = datetime.combine(dia, time(20, 0))  # y paramos al cierre

    while inicio < ultima:
        fin = inicio + timedelta(hours=duracion_horas)
        if dentro_de_horario(inicio, fin) and not hay_solape(sesion, inicio, fin):
            huecos.append(inicio)               # cabe → lo apuntamos
        inicio += timedelta(hours=1)            # probamos la hora siguiente

    return huecos



if __name__ == "__main__":
    # Pruebas rápidas (el 14/12/2026 es lunes)
    print(dentro_de_horario(datetime(2026, 12, 14, 10, 0), datetime(2026, 12, 14, 12, 0)))  # True:  mañana
    print(dentro_de_horario(datetime(2026, 12, 14, 13, 0), datetime(2026, 12, 14, 16, 0)))  # False: cruza el descanso
    print(dentro_de_horario(datetime(2026, 12, 14, 18, 0), datetime(2026, 12, 14, 20, 0)))  # True:  tarde
    print(dentro_de_horario(datetime(2026, 12, 19, 10, 0), datetime(2026, 12, 19, 11, 0)))  # False: sábado