"""CommandFlow — backend FastAPI.

Cableado del issue #7: `POST /api/v1/ejecutar` encadena
``generar_ir_texto`` -> ``MotorIR`` -> ``DISPOSITIVOS``.

Issue #8 (API REST y persistencia): cada ejecución se guarda en
PostgreSQL (``Ejecucion`` + ``ResultadoEjecucion`` + ``Notificacion``),
el estado de los dispositivos se sincroniza con la DB, y se exponen
los endpoints del ContratoAPI que faltaban: dispositivo por id,
historial de ejecuciones, notificaciones y ``/api/v1/docs``.

Si la base de datos está caída, la ejecución en memoria NO se rompe:
``POST /api/v1/ejecutar`` devuelve el resultado con
``persistencia.guardado == False`` y el detalle del fallo. Los
endpoints de historial sí necesitan la DB: sin ella devuelven 500
``INTERNAL_ERROR``, porque el historial solo vive ahí.

Al arrancar, si la DB tiene dispositivos se cargan desde ahí; si está
vacía se hace el seed de los 5 iniciales (idempotente).
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy import text

from app.db.database import SessionLocal, engine
from app.db.models import Ejecucion, Notificacion, ResultadoEjecucion
from app.db.persistencia import (
    asegurar_seed,
    cargar_dispositivos,
    guardar_ejecucion,
    notificacion_a_dict,
    resultado_a_dict,
    sincronizar_dispositivos,
    ejecucion_a_dict,
)
from app.dispositivos import DISPOSITIVOS, listar_dispositivos
from app.ejecutor.motor import MotorIR
from app.ir import generar_ir_texto
from app.semantico.tabla import tabla_desde_dicts
from app.lexer import LexerError
from app.parser import ParserError
from app.semantico import SemanticError

logger = logging.getLogger(__name__)


def _cargar_desde_db_al_arrancar() -> None:
    """Sincroniza DISPOSITIVOS con la DB al arrancar (o deja memoria)."""
    try:
        with SessionLocal() as db:
            asegurar_seed(db)
            filas = cargar_dispositivos(db)
            db.commit()
    except Exception as exc:  # DB caída: se sigue en memoria
        logger.warning("No se pudo cargar dispositivos desde la DB: %s", exc)
        return
    if filas:
        DISPOSITIVOS[:] = filas


@asynccontextmanager
async def lifespan(app: FastAPI):
    _cargar_desde_db_al_arrancar()
    yield


app = FastAPI(title="CommandFlow", version="1.0.0", lifespan=lifespan)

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


def _recurso_dispositivo(d: dict) -> dict:
    """DispositivoResource del ContratoAPI a partir del dict en memoria."""
    return {
        "id": d["id"],
        "identificador": d["id"],
        "tipo": d["tipo"],
        "nombre": d.get("nombre") or d["id"],
        "ubicacion": d.get("ubicacion"),
        "estado": d["estado"],
        "configuracion": dict(d.get("configuracion") or {}),
        "activo": d.get("activo", True),
        "operaciones": list(d.get("operaciones") or []),
    }


def _no_encontrado(mensaje: str) -> JSONResponse:
    return JSONResponse(
        status_code=404,
        content={
            "success": False,
            "message": mensaje,
            "data": None,
            "error": {"code": "NOT_FOUND", "message": mensaje},
        },
    )


def _error_interno(mensaje: str) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "message": mensaje,
            "data": None,
            "error": {"code": "INTERNAL_ERROR", "message": mensaje},
        },
    )


@app.get("/api/v1/dispositivos")
def dispositivos():
    """Dispositivos activos con su estado actual.

    Devuelve la lista simple (no la envoltura): el cliente del
    frontend (``frontend/src/services/api.ts``) espera un array.
    El ContratoAPI pide la envoltura aquí; ese cambio rompería al
    frontend actual y queda coordinado con el issue #9.
    """

    return [
        _recurso_dispositivo(d)
        for d in listar_dispositivos()
        if d.get("activo", True)
    ]


@app.get("/api/v1/dispositivos/{identificador}")
def dispositivo_por_id(identificador: str):
    """Detalle de un dispositivo. 404 si no existe o está inactivo."""

    for d in listar_dispositivos():
        if d["id"] == identificador:
            if not d.get("activo", True):
                return _no_encontrado(
                    f"El dispositivo '{identificador}' no existe o no está activo."
                )
            return {
                "success": True,
                "message": "Dispositivo encontrado.",
                "data": _recurso_dispositivo(d),
            }
    return _no_encontrado(f"El dispositivo '{identificador}' no existe.")


@app.get("/api/v1/ejecuciones")
def listar_ejecuciones():
    """Historial de ejecuciones, de la más reciente a la más antigua."""

    try:
        with SessionLocal() as db:
            filas = (
                db.query(Ejecucion)
                .order_by(Ejecucion.creado_en.desc(), Ejecucion.id.desc())
                .all()
            )
            datos = [ejecucion_a_dict(f) for f in filas]
    except Exception as exc:
        return _error_interno(f"No se pudo consultar el historial: {exc}")
    return {
        "success": True,
        "message": "Ejecuciones listadas.",
        "data": datos,
    }


@app.get("/api/v1/ejecuciones/{ejecucion_id}")
def ejecucion_por_id(ejecucion_id: int):
    """Detalle de una ejecución con sus resultados. 404 si no existe."""

    try:
        with SessionLocal() as db:
            fila = db.query(Ejecucion).filter_by(id=ejecucion_id).one_or_none()
            if fila is None:
                return _no_encontrado(f"La ejecución {ejecucion_id} no existe.")
            resultados = (
                db.query(ResultadoEjecucion)
                .filter_by(ejecucion_id=ejecucion_id)
                .order_by(ResultadoEjecucion.id)
                .all()
            )
            datos = ejecucion_a_dict(
                fila, resultados=[resultado_a_dict(r) for r in resultados]
            )
    except Exception as exc:
        return _error_interno(f"No se pudo consultar la ejecución: {exc}")
    return {
        "success": True,
        "message": "Ejecución encontrada.",
        "data": datos,
    }


@app.get("/api/v1/notificaciones")
def listar_notificaciones(leida: bool | None = None):
    """Notificaciones, de la más reciente a la más antigua.

    Filtro opcional: ``?leida=true`` o ``?leida=false``.
    """

    try:
        with SessionLocal() as db:
            consulta = db.query(Notificacion).order_by(
                Notificacion.creado_en.desc(), Notificacion.id.desc()
            )
            if leida is not None:
                consulta = consulta.filter_by(leida=leida)
            datos = [notificacion_a_dict(f) for f in consulta.all()]
    except Exception as exc:
        return _error_interno(f"No se pudo consultar las notificaciones: {exc}")
    return {
        "success": True,
        "message": "Notificaciones listadas.",
        "data": datos,
    }


@app.patch("/api/v1/notificaciones/{notificacion_id}/leer")
def marcar_notificacion_leida(notificacion_id: int):
    """Marca una notificación como leída. 404 si no existe."""

    try:
        with SessionLocal() as db:
            fila = (
                db.query(Notificacion)
                .filter_by(id=notificacion_id)
                .one_or_none()
            )
            if fila is None:
                return _no_encontrado(
                    f"La notificación {notificacion_id} no existe."
                )
            fila.leida = True
            db.commit()
            datos = notificacion_a_dict(fila)
    except Exception as exc:
        return _error_interno(
            f"No se pudo marcar la notificación como leída: {exc}"
        )
    return {
        "success": True,
        "message": "Notificación marcada como leída.",
        "data": datos,
    }


@app.post("/api/v1/notificaciones/leer-todas")
def marcar_notificaciones_leidas():
    """Marca todas las notificaciones no leídas como leídas."""

    try:
        with SessionLocal() as db:
            cantidad = (
                db.query(Notificacion).filter_by(leida=False).update(
                    {"leida": True}
                )
            )
            db.commit()
    except Exception as exc:
        return _error_interno(
            f"No se pudo marcar las notificaciones como leídas: {exc}"
        )
    return {
        "success": True,
        "message": "Notificaciones marcadas como leídas.",
        "data": {"leidas": cantidad},
    }


@app.get("/api/v1/docs", include_in_schema=False)
def docs():
    """Documentación interactiva (Swagger UI) según el ContratoAPI."""

    return RedirectResponse(url="/docs")


@app.get("/api/v1/docs.json", include_in_schema=False)
def docs_json():
    """Especificación OpenAPI según el ContratoAPI."""

    return JSONResponse(app.openapi())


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


def _persistir_ejecucion(texto: str, ir: list[str], estado: str, resultado: dict) -> dict:
    """Guarda la ejecución y sincroniza dispositivos; nunca lanza.

    Devuelve ``{"guardado": True, "ejecucion_id": id}`` o
    ``{"guardado": False, "detalle": ...}`` si la DB está caída.
    """
    try:
        with SessionLocal() as db:
            dispositivos_ids = sincronizar_dispositivos(
                db, resultado["dispositivos_todos"]
            )
            ejecucion_id = guardar_ejecucion(
                db,
                texto=texto,
                ir=ir,
                estado=estado,
                resultados=resultado["resultados"],
                notificaciones=resultado["notificaciones"],
                dispositivos_ids=dispositivos_ids,
            )
            db.commit()
    except Exception as exc:
        logger.warning("No se pudo persistir la ejecución: %s", exc)
        return {"guardado": False, "detalle": str(exc)}
    return {"guardado": True, "ejecucion_id": ejecucion_id}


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
        # La validación semántica usa el estado actual, no solo los 5
        # iniciales (issue #11): un dispositivo creado con CREAR en una
        # petición anterior existe para la siguiente, y uno eliminado
        # sigue registrado como inactivo.
        ir = generar_ir_texto(texto, tabla_desde_dicts(listar_dispositivos()))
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
    persistencia = _persistir_ejecucion(texto, ir, estado, resultado)

    return {
        "success": True,
        "message": "Comando ejecutado." if estado == "COMPLETADA" else "Comando ejecutado con errores.",
        "data": {
            "id": persistencia.get("ejecucion_id"),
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
            "persistencia": persistencia,
        },
    }
