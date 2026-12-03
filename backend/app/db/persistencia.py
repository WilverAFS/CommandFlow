"""Persistencia de CommandFlow (issue #8).

Funciones de acceso a PostgreSQL con SQLAlchemy, separadas de los
endpoints para poder probarlas con una sesión inyectada.

Reglas:
- Todas las funciones reciben una ``Session`` ya abierta; hacen
  ``flush()`` pero NO ``commit()``: quien llama decide cuándo confirmar,
  para que la ejecución y la sincronización de dispositivos se confirmen
  juntas (o se reviertan juntas).
- Si la base de datos no está disponible, quien llama captura la
  excepción y la ejecución en memoria sigue: la persistencia es un
  registro duradero, no un requisito para ejecutar.
- Los modelos usan JSONB de PostgreSQL; en las pruebas se usa SQLite
  con una copia de las tablas adaptada (ver test_api_persistencia.py).
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.db.models import Dispositivo, Ejecucion, Notificacion, ResultadoEjecucion, TipoDispositivo
from app.db.seed import DISPOSITIVOS as DISPOSITIVOS_SEED
from app.db.seed import TIPOS as TIPOS_SEED
from app.semantico.tabla import ESTADOS_POR_TIPO, OPERACIONES_POR_TIPO


def dispositivo_a_dict(fila: Dispositivo) -> dict:
    """DispositivoResource del ContratoAPI a partir de una fila."""
    return {
        "id": fila.identificador,
        "identificador": fila.identificador,
        "tipo": fila.tipo.nombre if fila.tipo is not None else None,
        "nombre": fila.nombre,
        "ubicacion": fila.ubicacion,
        "estado": fila.estado,
        "configuracion": dict(fila.configuracion or {}),
        "activo": fila.activo,
        "operaciones": list(OPERACIONES_POR_TIPO.get(fila.tipo.nombre, ()))
        if fila.tipo is not None
        else [],
    }


def ejecucion_a_dict(fila: Ejecucion, resultados: list[dict] | None = None) -> dict:
    """EjecucionResource; sin ``resultados`` es el resumen del historial."""
    datos: dict = {
        "id": fila.id,
        "texto": fila.texto,
        "estado": fila.estado,
        "creado_en": fila.creado_en.isoformat() if fila.creado_en else None,
    }
    if resultados is not None:
        datos["ir"] = list(fila.ir_json or [])
        datos["resultados"] = resultados
    return datos


def resultado_a_dict(fila: ResultadoEjecucion) -> dict:
    """ResultadoEjecucionResource a partir de una fila."""
    return {
        "linea": fila.linea,
        "instruccion": fila.instruccion,
        "resultado": fila.resultado,
        "mensaje": fila.mensaje,
        "codigo_error": fila.codigo_error,
        "dispositivo": fila.dispositivo.identificador if fila.dispositivo is not None else None,
    }


def notificacion_a_dict(fila: Notificacion) -> dict:
    """NotificacionResource a partir de una fila."""
    return {
        "id": fila.id,
        "mensaje": fila.mensaje,
        "leida": fila.leida,
        "ejecucion_id": fila.ejecucion_id,
        "creado_en": fila.creado_en.isoformat() if fila.creado_en else None,
    }


def asegurar_seed(db: Session) -> dict:
    """Inserta tipos y dispositivos iniciales si la base está vacía.

    Idempotente: solo inserta lo que falta (misma regla que
    ``app.db.seed.seed_db``, pero sobre la sesión que se le pasa).
    """
    insertados = {"tipos": 0, "dispositivos": 0}
    tipos: dict[str, TipoDispositivo] = {}
    for tipo in TIPOS_SEED:
        fila = db.query(TipoDispositivo).filter_by(nombre=tipo["nombre"]).one_or_none()
        if fila is None:
            fila = TipoDispositivo(**tipo)
            db.add(fila)
            db.flush()
            insertados["tipos"] += 1
        tipos[tipo["nombre"]] = fila

    for dispositivo in DISPOSITIVOS_SEED:
        existe = (
            db.query(Dispositivo)
            .filter_by(identificador=dispositivo["identificador"])
            .one_or_none()
        )
        if existe is None:
            db.add(
                Dispositivo(
                    tipo_id=tipos[dispositivo["tipo"]].id,
                    identificador=dispositivo["identificador"],
                    nombre=dispositivo["nombre"],
                    ubicacion=dispositivo["ubicacion"],
                    estado=dispositivo["estado"],
                    configuracion=dispositivo["configuracion"],
                )
            )
            insertados["dispositivos"] += 1
    db.flush()
    return insertados


def cargar_dispositivos(db: Session) -> list[dict]:
    """Todos los dispositivos de la DB en la forma de ``dispositivos.py``.

    Devuelve ``[]`` si la tabla está vacía (el arranque usa entonces los
    5 iniciales en memoria y el seed los insertará en la DB).
    """
    filas = db.query(Dispositivo).order_by(Dispositivo.id).all()
    return [
        {
            "id": fila.identificador,
            "tipo": fila.tipo.nombre,
            "estado": fila.estado,
            "nombre": fila.nombre,
            "ubicacion": fila.ubicacion,
            "configuracion": dict(fila.configuracion or {}),
            "activo": fila.activo,
            "operaciones": list(OPERACIONES_POR_TIPO.get(fila.tipo.nombre, ())),
        }
        for fila in filas
    ]


def _tipo_o_crear(db: Session, nombre_tipo: str) -> TipoDispositivo:
    fila = db.query(TipoDispositivo).filter_by(nombre=nombre_tipo).one_or_none()
    if fila is None:
        fila = TipoDispositivo(
            nombre=nombre_tipo,
            estados_admitidos=list(ESTADOS_POR_TIPO.get(nombre_tipo, ())),
        )
        db.add(fila)
        db.flush()
    return fila


def sincronizar_dispositivos(db: Session, dispositivos: list[dict]) -> dict:
    """Escribe en la DB el estado en memoria tras una ejecución.

    Actualiza estado, configuración, activo, nombre y ubicación; crea
    las filas que no existen (p. ej. un clima2 creado por comando).
    Devuelve ``{identificador: id_en_db}`` para resolver las FK de
    los resultados de la ejecución.
    """
    ids: dict[str, int] = {}
    for d in dispositivos:
        fila = (
            db.query(Dispositivo).filter_by(identificador=d["id"]).one_or_none()
        )
        if fila is None:
            tipo = _tipo_o_crear(db, d["tipo"])
            fila = Dispositivo(
                tipo_id=tipo.id,
                identificador=d["id"],
                nombre=d.get("nombre") or d["id"],
                ubicacion=d.get("ubicacion"),
                estado=d["estado"],
                configuracion=d.get("configuracion") or {},
                activo=d.get("activo", True),
            )
            db.add(fila)
        else:
            fila.estado = d["estado"]
            fila.configuracion = d.get("configuracion") or {}
            fila.activo = d.get("activo", True)
            if d.get("nombre"):
                fila.nombre = d["nombre"]
            if "ubicacion" in d:
                fila.ubicacion = d["ubicacion"]
        db.flush()
        ids[d["id"]] = fila.id
    return ids


def guardar_ejecucion(
    db: Session,
    *,
    texto: str,
    ir: list[str],
    estado: str,
    resultados: list[dict],
    notificaciones: list[str],
    dispositivos_ids: dict[str, int],
) -> int:
    """Guarda la cabecera, sus resultados y sus notificaciones.

    No hace ``commit()``: quien llama confirma junto con la
    sincronización de dispositivos.
    """
    ejecucion = Ejecucion(texto=texto, ir_json=list(ir), estado=estado)
    db.add(ejecucion)
    db.flush()

    for r in resultados:
        dispositivo_id = None
        if r.get("dispositivo"):
            dispositivo_id = dispositivos_ids.get(r["dispositivo"])
        db.add(
            ResultadoEjecucion(
                ejecucion_id=ejecucion.id,
                dispositivo_id=dispositivo_id,
                linea=r.get("linea"),
                instruccion=r.get("instruccion"),
                resultado=r.get("resultado", "OK"),
                mensaje=r.get("mensaje"),
                codigo_error=r.get("codigo_error"),
            )
        )

    for mensaje in notificaciones:
        db.add(Notificacion(ejecucion_id=ejecucion.id, mensaje=mensaje))

    db.flush()
    return ejecucion.id
