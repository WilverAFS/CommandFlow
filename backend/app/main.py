"""CommandFlow — backend FastAPI."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.dispositivos import listar_dispositivos

app = FastAPI(title="CommandFlow", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def salud():
    """Salud del servicio."""
    return {"status": "ok"}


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
