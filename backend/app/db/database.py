"""Conexión a PostgreSQL de CommandFlow.

La URL se toma de DATABASE_URL (ver backend/.env.example). En Docker Compose
la fija el servicio backend; en local se lee del archivo .env.

El valor por defecto de abajo es SOLO para desarrollo local (un PostgreSQL
propio con ese usuario y contraseña). En producción la contraseña real va
en el .env del despliegue y es distinta: nunca uses el valor por defecto
fuera de tu máquina.
"""

import os

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://commandflow:commandflow@localhost:5432/commandflow",
)

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db() -> Session:
    """Sesión de base de datos para los endpoints de FastAPI."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
