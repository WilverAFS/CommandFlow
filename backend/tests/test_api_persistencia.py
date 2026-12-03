"""Pruebas de la API REST y la persistencia (issue #8).

Cubren los 3 criterios de aceptación del issue, más los endpoints
nuevos del ContratoAPI y la degradación sin base de datos.

La base de datos real es PostgreSQL, pero en este entorno no hay
servidor Postgres ni Docker: las pruebas usan SQLite en memoria con
una copia de las tablas adaptada (JSONB -> JSON, BigInteger PK ->
Integer, y sin los ``server_default`` con cast ``::jsonb`` que
SQLite no acepta). Los modelos y las consultas son los mismos; la
verificación contra PostgreSQL real queda para el issue #10 (Docker).
"""

import copy
import warnings

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import BigInteger, Integer, JSON, MetaData, Table, create_engine
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.exc import SADeprecationWarning
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.main as main
from app.db.models import Base, Dispositivo, Ejecucion, Notificacion, ResultadoEjecucion
from app.db.persistencia import asegurar_seed
from app.dispositivos import DISPOSITIVOS

cliente = TestClient(main.app)


def _crear_motor_sqlite():
    """Motor SQLite en memoria con las tablas del proyecto adaptadas."""
    meta = MetaData()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SADeprecationWarning)
        for tabla in Base.metadata.tables.values():
            columnas = []
            for c in tabla.columns:
                copia = c.copy()
                if isinstance(copia.type, JSONB):
                    copia.type = JSON()
                if isinstance(copia.type, BigInteger) and copia.primary_key:
                    copia.type = Integer()
                if copia.server_default is not None and "::" in str(
                    copia.server_default.arg
                ):
                    copia.server_default = None
                columnas.append(copia)
            Table(tabla.name, meta, *columnas)
    motor = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    meta.create_all(motor)
    return motor


@pytest.fixture
def fabrica_sesiones(monkeypatch):
    """SessionLocal de la app apuntando a SQLite en memoria."""
    fabrica = sessionmaker(bind=_crear_motor_sqlite(), autoflush=False, autocommit=False)
    monkeypatch.setattr(main, "SessionLocal", fabrica)
    return fabrica


@pytest.fixture
def db_semilla(fabrica_sesiones):
    """DB con los 5 dispositivos iniciales (seed idempotente)."""
    with fabrica_sesiones() as db:
        asegurar_seed(db)
        db.commit()
    return fabrica_sesiones


@pytest.fixture(autouse=True)
def _restaurar_dispositivos():
    copia = copy.deepcopy(DISPOSITIVOS)
    yield
    DISPOSITIVOS[:] = copia


def _sesion(fabrica):
    return fabrica()


# ---------------------------------------------------------------------------
# Criterios de aceptación del issue #8
# ---------------------------------------------------------------------------


def test_post_ejecutar_encender_led1_persiste_y_queda_encendido(db_semilla):
    respuesta = cliente.post("/api/v1/ejecutar", json={"texto": "ENCENDER led1"})
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["success"] is True
    assert cuerpo["data"]["estado"] == "COMPLETADA"
    assert cuerpo["data"]["persistencia"]["guardado"] is True
    ejecucion_id = cuerpo["data"]["id"]
    assert isinstance(ejecucion_id, int)

    # La ejecución y sus resultados quedaron en la DB.
    with _sesion(db_semilla) as db:
        ejecucion = db.query(Ejecucion).filter_by(id=ejecucion_id).one()
        assert ejecucion.texto == "ENCENDER led1"
        assert ejecucion.estado == "COMPLETADA"
        assert ejecucion.ir_json == ["SET_STATE led1 ON", "HALT"]
        resultados = (
            db.query(ResultadoEjecucion).filter_by(ejecucion_id=ejecucion_id).all()
        )
        assert any(r.resultado == "OK" for r in resultados)
        led1 = db.query(Dispositivo).filter_by(identificador="led1").one()
        assert led1.estado == "ENCENDIDO"

    # GET refleja el estado actual.
    dispositivos = cliente.get("/api/v1/dispositivos").json()
    led1 = next(d for d in dispositivos if d["id"] == "led1")
    assert led1["estado"] == "ENCENDIDO"


def test_post_ejecutar_dispositivo_inexistente_devuelve_error_semantico(db_semilla):
    respuesta = cliente.post(
        "/api/v1/ejecutar", json={"texto": "ENCENDER dispositivo99"}
    )
    assert respuesta.status_code == 422
    cuerpo = respuesta.json()
    assert cuerpo["success"] is False
    assert cuerpo["error"]["code"] == "SEM_DEVICE_NOT_FOUND"
    assert cuerpo["error"]["stage"] == "SEMANTIC"

    # No se guardó ninguna ejecución (el motor rechazó el programa).
    with _sesion(db_semilla) as db:
        assert db.query(Ejecucion).count() == 0


def test_get_dispositivos_muestra_los_5_con_su_estado(db_semilla):
    dispositivos = cliente.get("/api/v1/dispositivos").json()
    assert len(dispositivos) == 5
    estados = {d["id"]: d["estado"] for d in dispositivos}
    assert estados == {
        "led1": "APAGADO",
        "led2": "ENCENDIDO",
        "alarma1": "ACTIVADA",
        "ventilador1": "APAGADO",
        "clima1": "APAGADO",
    }


# ---------------------------------------------------------------------------
# Endpoints nuevos del ContratoAPI
# ---------------------------------------------------------------------------


def test_get_dispositivo_por_id_y_404(db_semilla):
    respuesta = cliente.get("/api/v1/dispositivos/clima1")
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["success"] is True
    assert cuerpo["data"]["identificador"] == "clima1"
    assert cuerpo["data"]["configuracion"] == {"temperatura": 24, "modo": "AUTOMATICO"}
    assert cuerpo["data"]["activo"] is True

    respuesta = cliente.get("/api/v1/dispositivos/dispositivo99")
    assert respuesta.status_code == 404
    assert respuesta.json()["error"]["code"] == "NOT_FOUND"


def test_get_dispositivos_filtra_inactivos(db_semilla):
    cliente.post("/api/v1/ejecutar", json={"texto": "ELIMINAR DISPOSITIVO led2"})
    dispositivos = cliente.get("/api/v1/dispositivos").json()
    assert "led2" not in [d["id"] for d in dispositivos]
    assert len(dispositivos) == 4

    respuesta = cliente.get("/api/v1/dispositivos/led2")
    assert respuesta.status_code == 404
    assert respuesta.json()["error"]["code"] == "NOT_FOUND"


def test_get_ejecuciones_lista_y_detalle(db_semilla):
    cliente.post("/api/v1/ejecutar", json={"texto": "ENCENDER led1"})
    cliente.post("/api/v1/ejecutar", json={"texto": "APAGAR led1"})

    respuesta = cliente.get("/api/v1/ejecuciones")
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["success"] is True
    assert len(cuerpo["data"]) == 2
    # La más reciente primero.
    assert cuerpo["data"][0]["texto"] == "APAGAR led1"
    assert cuerpo["data"][1]["texto"] == "ENCENDER led1"
    # El resumen no trae resultados ni IR.
    assert "resultados" not in cuerpo["data"][0]
    assert "ir" not in cuerpo["data"][0]

    ejecucion_id = cuerpo["data"][0]["id"]
    respuesta = cliente.get(f"/api/v1/ejecuciones/{ejecucion_id}")
    assert respuesta.status_code == 200
    detalle = respuesta.json()["data"]
    assert detalle["texto"] == "APAGAR led1"
    assert detalle["ir"] == ["SET_STATE led1 OFF", "HALT"]
    assert detalle["resultados"]
    assert all(r["resultado"] == "OK" for r in detalle["resultados"])

    respuesta = cliente.get("/api/v1/ejecuciones/9999")
    assert respuesta.status_code == 404
    assert respuesta.json()["error"]["code"] == "NOT_FOUND"


def test_get_notificaciones_y_filtro_leida(db_semilla):
    cliente.post("/api/v1/ejecutar", json={"texto": 'NOTIFICAR "Temperatura ajustada"'})

    respuesta = cliente.get("/api/v1/notificaciones")
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["success"] is True
    assert len(cuerpo["data"]) == 1
    notificacion = cuerpo["data"][0]
    assert notificacion["mensaje"] == "Temperatura ajustada"
    assert notificacion["leida"] is False
    assert notificacion["ejecucion_id"] is not None

    assert cliente.get("/api/v1/notificaciones?leida=true").json()["data"] == []
    no_leidas = cliente.get("/api/v1/notificaciones?leida=false").json()["data"]
    assert len(no_leidas) == 1


def test_crear_dispositivo_persiste_en_db(db_semilla):
    respuesta = cliente.post(
        "/api/v1/ejecutar",
        json={"texto": 'CREAR DISPOSITIVO clima2 TIPO CLIMA NOMBRE "Recámara"'},
    )
    assert respuesta.status_code == 200

    with _sesion(db_semilla) as db:
        clima2 = db.query(Dispositivo).filter_by(identificador="clima2").one()
        assert clima2.estado == "APAGADO"
        assert clima2.activo is True
        assert clima2.configuracion == {"temperatura": 24, "modo": "AUTOMATICO"}

    assert any(
        d["id"] == "clima2" for d in cliente.get("/api/v1/dispositivos").json()
    )


def test_docs_json_responde_openapi(db_semilla):
    respuesta = cliente.get("/api/v1/docs.json")
    assert respuesta.status_code == 200
    assert "openapi" in respuesta.json()
    assert "/api/v1/ejecutar" in str(respuesta.json()["paths"])


# ---------------------------------------------------------------------------
# Degradación sin base de datos y arranque
# ---------------------------------------------------------------------------


def test_ejecucion_sigue_sin_db(monkeypatch):
    def _fabrica_rota():
        raise ConnectionError("postgres no disponible")

    monkeypatch.setattr(main, "SessionLocal", _fabrica_rota)
    respuesta = cliente.post("/api/v1/ejecutar", json={"texto": "ENCENDER led1"})
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["success"] is True
    assert cuerpo["data"]["persistencia"]["guardado"] is False
    assert cuerpo["data"]["id"] is None
    led1 = next(
        d for d in cliente.get("/api/v1/dispositivos").json() if d["id"] == "led1"
    )
    assert led1["estado"] == "ENCENDIDO"


def test_seed_es_idempotente(fabrica_sesiones):
    with fabrica_sesiones() as db:
        assert asegurar_seed(db) == {"tipos": 4, "dispositivos": 5}
        db.commit()
    with fabrica_sesiones() as db:
        assert asegurar_seed(db) == {"tipos": 0, "dispositivos": 0}
        db.commit()
        assert db.query(Dispositivo).count() == 5


def test_arranque_carga_dispositivos_desde_db(fabrica_sesiones):
    with fabrica_sesiones() as db:
        asegurar_seed(db)
        led1 = db.query(Dispositivo).filter_by(identificador="led1").one()
        led1.estado = "ENCENDIDO"
        db.commit()

    with TestClient(main.app) as cliente_arranque:
        dispositivos = cliente_arranque.get("/api/v1/dispositivos").json()
    led1 = next(d for d in dispositivos if d["id"] == "led1")
    assert led1["estado"] == "ENCENDIDO"
