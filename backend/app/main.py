"""CommandFlow — backend FastAPI."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.db.database import engine
from app.dispositivos import listar_dispositivos

app = FastAPI(title="CommandFlow", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def salud():
    """Salud del servicio (compatibilidad)."""
    return {"status": "ok"}


@app.get("/api/v1/health")
def salud_v1():
    """Salud del servicio según el contrato de API."""
    try:
        with engine.connect() as conexion:
            conexion.execute(text("SELECT 1"))
        base_datos = "up"
    except Exception:
        base_datos = "down"
    return {
        "success": True,
        "message": "Servicio disponible.",
        "data": {
            "status": "ok",
            "database": base_datos,
            "version": app.version,
        },
    }


@app.get("/api/v1/dispositivos")
def dispositivos():
    """Dispositivos simulados con su estado actual."""
    return listar_dispositivos()


@app.post("/api/v1/ejecutar")
def ejecutar(instruccion: dict):
    """Ejecuta una o varias instrucciones. Pendiente: motor del lenguaje."""
    return {
        "error": "no implementado",
        "detalle": "El motor de interpretación aún no está implementado.",
        "recibido": instruccion,
    }
