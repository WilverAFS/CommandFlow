"""Pruebas de las notificaciones: leer una y leer todas.

Cubre los endpoints nuevos PATCH /api/v1/notificaciones/{id}/leer y
POST /api/v1/notificaciones/leer-todas, además del filtro
?leida=true/false de GET /api/v1/notificaciones.

La base de datos es SQLite en memoria con las tablas adaptadas, igual
que en test_api_persistencia.py (JSONB -> JSON, BigInteger PK ->
Integer). Las notificaciones se crean ejecutando NOTIFICAR por la API.
"""

import warnings

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import BigInteger, Integer, JSON, MetaData, Table, create_engine
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.exc import SADeprecationWarning
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.main as main
from app.db.models import Base
from app.db.persistencia import asegurar_seed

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


def _notificar(mensaje: str) -> int:
    """Crea una notificación con NOTIFICAR y devuelve su id."""
    respuesta = cliente.post(
        "/api/v1/ejecutar", json={"texto": f'NOTIFICAR "{mensaje}"'}
    )
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["success"] is True
    notas = cliente.get("/api/v1/notificaciones").json()["data"]
    return next(n["id"] for n in notas if n["mensaje"] == mensaje)


def test_leer_una_notificacion_la_marca_como_leida(db_semilla):
    nid = _notificar("Prueba leer una")

    respuesta = cliente.patch(f"/api/v1/notificaciones/{nid}/leer")
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["success"] is True
    assert cuerpo["data"]["id"] == nid
    assert cuerpo["data"]["leida"] is True
    assert cuerpo["data"]["mensaje"] == "Prueba leer una"

    sin_leer = cliente.get("/api/v1/notificaciones?leida=false").json()["data"]
    assert all(n["id"] != nid for n in sin_leer)
    leidas = cliente.get("/api/v1/notificaciones?leida=true").json()["data"]
    assert any(n["id"] == nid for n in leidas)


def test_leer_notificacion_inexistente_devuelve_404(db_semilla):
    respuesta = cliente.patch("/api/v1/notificaciones/999999/leer")
    assert respuesta.status_code == 404
    cuerpo = respuesta.json()
    assert cuerpo["success"] is False
    assert cuerpo["error"]["code"] == "NOT_FOUND"


def test_leer_todas_marca_solo_las_no_leidas(db_semilla):
    primera = _notificar("Primera")
    _notificar("Segunda")
    cliente.patch(f"/api/v1/notificaciones/{primera}/leer")

    respuesta = cliente.post("/api/v1/notificaciones/leer-todas")
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["success"] is True
    assert cuerpo["data"]["leidas"] == 1

    sin_leer = cliente.get("/api/v1/notificaciones?leida=false").json()["data"]
    assert sin_leer == []
    leidas = cliente.get("/api/v1/notificaciones?leida=true").json()["data"]
    assert len(leidas) == 2


def test_leer_todas_sin_notificaciones_devuelve_cero(db_semilla):
    respuesta = cliente.post("/api/v1/notificaciones/leer-todas")
    assert respuesta.status_code == 200
    assert respuesta.json()["data"]["leidas"] == 0
