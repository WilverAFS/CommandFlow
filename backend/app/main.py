"""CommandFlow — backend FastAPI.

Cableado del issue #7: `POST /api/v1/ejecutar` ya no devuelve
"no implementado". Ahora encadena:

    texto -> generar_ir_texto(texto)  # lista de IR, ya optimizada
          -> MotorIR(listar_dispositivos()).ejecutar(ir)
          -> escribe el resultado de vuelta en DISPOSITIVOS

Los endpoints /health, /api/v1/health y /api/v1/dispositivos
quedan tal cual estaban en `develop`.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.db.database import engine
from app.dispositivos import DISPOSITIVOS, listar_dispositivos
from app.ejecutor.motor import MotorIR
from app.ir import generar_ir_texto
from app.lexer import LexerError
from app.parser import ParserError
from app.semantico import SemanticError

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


def _extraer_texto(cuerpo: dict) -> str | None:
    """Acepta {"comando": ...} y {"texto": ...} (ContratoAPI)."""
    if not isinstance(cuerpo, dict):
        return None
    for clave in ("comando", "texto", "instruccion", "command"):
        valor = cuerpo.get(clave)
        if isinstance(valor, str) and valor.strip():
            return valor.strip()
    return None


def _error_motor(exc: Exception) -> JSONResponse:
    detalle = exc.to_dict() if hasattr(exc, "to_dict") else {
        "stage": "EXECUTION",
        "line": 1,
        "column": 1,
        "code": "EXECUTOR_ERROR",
        "message": str(exc),
    }
    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "message": detalle["message"],
            "data": None,
            "error": detalle,
        },
    )


#: Estado de la VM (Tabla 12 de la documentación) -> estado de la
#: ejecución según el ContratoAPI (EjecucionResource).
_ESTADO_EJECUCION = {
    "SUCCESS": "COMPLETADA",
    "PARTIAL": "CON_ERRORES",
    "FAILED": "FALLIDA",
}


@app.post("/api/v1/ejecutar")
def ejecutar(instruccion: dict):
    """Ejecuta una o varias instrucciones sobre los dispositivos en memoria."""
    texto = _extraer_texto(instruccion)
    if texto is None:
        return JSONResponse(
            status_code=422,
            content={
                "success": False,
                "message": "Falta el texto del comando.",
                "data": None,
                "error": {
                    "stage": "VALIDATION",
                    "line": 1,
                    "column": 1,
                    "code": "VALIDATION_ERROR",
                    "message": "El cuerpo debe incluir 'comando' o 'texto'.",
                },
            },
        )

    try:
        ir = generar_ir_texto(texto)
        resultado = MotorIR(listar_dispositivos()).ejecutar(ir)
    except (LexerError, ParserError, SemanticError) as exc:
        # Errores del motor (léxico, sintáctico o semántico): 422 con
        # code/stage/line/column, según el ContratoAPI. No rompen el
        # servidor y no se ejecuta nada.
        return _error_motor(exc)
    except Exception as exc:  # pragma: no cover - salvaguarda
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "message": "Error interno del servidor.",
                "data": None,
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": str(exc),
                },
            },
        )

    # Escribir de vuelta en la lista global: sin esto, el siguiente
    # GET /api/v1/dispositivos seguiría mostrando el estado viejo.
    # Se usa `dispositivos_todos` (incluye los eliminados lógicamente,
    # con activo=False) y se reasigna en sitio ([:]) para no romper
    # otras referencias a la lista DISPOSITIVOS.
    DISPOSITIVOS[:] = resultado["dispositivos_todos"]

    estado = _ESTADO_EJECUCION[resultado["estado"]]
    return {
        "success": True,
        "message": "Comando ejecutado." if estado == "COMPLETADA" else "Comando ejecutado con errores.",
        "data": {
            "texto": texto,
            "comando_original": texto,
            "estado": estado,
            "ir": ir,
            "ir_generado": ir,
            "ir_optimizado": ir,
            "resultados": resultado["resultados"],
            "dispositivos": resultado["dispositivos"],
            "registro": resultado["registro"],
            "notificaciones": resultado["notificaciones"],
            "correos": resultado["correos"],
        },
    }
