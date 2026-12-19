"""Contraseñas cifradas, tokens con rol y los "porteros" de cada endpoint."""
import os
import re
import secrets
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from dotenv import load_dotenv
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

load_dotenv()

JWT_SECRETO = os.getenv("JWT_SECRETO")         # con esto se FIRMAN los tokens: nadie puede falsificarlos sin él
TATUADOR_EMAIL = os.getenv("TATUADOR_EMAIL")
TATUADOR_CONTRASENA = os.getenv("TATUADOR_CONTRASENA")
HORAS_TOKEN = 8                                 # una jornada de trabajo; después hay que volver a entrar


# ─── Contraseñas ─────────────────────────────────────────────────────────────

def cifrar(contrasena: str) -> str:
    """"hola123" → "$2b$12$..." (un hash: no se puede volver atrás)."""
    return bcrypt.hashpw(contrasena.encode(), bcrypt.gensalt()).decode()


def comprobar(contrasena: str, hash_guardado: str) -> bool:
    """¿Esta contraseña es la que se cifró en ese hash?"""
    return bcrypt.checkpw(contrasena.encode(), hash_guardado.encode())


def es_el_tatuador(email: str, contrasena: str) -> bool:
    # compare_digest tarda lo mismo acierte o falle: así no se puede adivinar letra a letra midiendo tiempos
    return (secrets.compare_digest(email.lower(), (TATUADOR_EMAIL or "").lower())
            and secrets.compare_digest(contrasena, TATUADOR_CONTRASENA or ""))


# ─── Teléfonos ───────────────────────────────────────────────────────────────

def normalizar_telefono(telefono: str) -> str:
    """"+34 610 36 96 13", "610369613"... → "34610369613" (el formato del bot de WhatsApp)."""
    numeros = re.sub(r"\D", "", telefono)       # quitamos todo lo que no sea un dígito
    if len(numeros) == 9:                        # número español sin prefijo
        numeros = "34" + numeros
    return numeros


# ─── Tokens ──────────────────────────────────────────────────────────────────

def crear_token(rol: str, nombre: str, telefono: str | None = None) -> str:
    """Un JWT: datos + firma. Angular puede LEERLO, pero no cambiarlo sin romper la firma."""
    datos = {
        "rol": rol,                              # "cliente" o "tatuador"
        "nombre": nombre,
        "telefono": telefono,
        "exp": datetime.now(timezone.utc) + timedelta(hours=HORAS_TOKEN),  # caduca solo
    }
    return jwt.encode(datos, JWT_SECRETO, algorithm="HS256")


lector_token = HTTPBearer(auto_error=False)     # lee la cabecera "Authorization: Bearer ..."


def usuario_actual(credenciales: HTTPAuthorizationCredentials | None = Depends(lector_token)) -> dict:
    """Portero general: sin token válido → 401."""
    if credenciales is None:
        raise HTTPException(status_code=401, detail="Tienes que iniciar sesión")
    try:
        return jwt.decode(credenciales.credentials, JWT_SECRETO, algorithms=["HS256"])
    except jwt.InvalidTokenError:                # caducado, falsificado o mal formado
        raise HTTPException(status_code=401, detail="La sesión ha caducado. Vuelve a entrar")


def solo_tatuador(usuario: dict = Depends(usuario_actual)) -> dict:
    """Portero del panel: con sesión, pero de cliente → 403."""
    if usuario["rol"] != "tatuador":
        raise HTTPException(status_code=403, detail="Solo el tatuador puede hacer esto")
    return usuario


def solo_cliente(usuario: dict = Depends(usuario_actual)) -> dict:
    if usuario["rol"] != "cliente":
        raise HTTPException(status_code=403, detail="Esta zona es para clientes")
    return usuario
