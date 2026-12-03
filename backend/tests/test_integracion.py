"""Pruebas de integración de punta a punta (issue #11).

Verifican el sistema completo por la API, como lo usa la consola web:
consola -> API -> motor -> ejecutor -> panel actualizado, con la
persistencia en la base de datos y las notificaciones visibles en el
historial. Cubren:

- El flujo completo consola -> API -> motor -> ejecutor -> panel.
- Las 13 pruebas funcionales obligatorias del documento del docente
  (sección 16 de la consigna).
- Los 9 escenarios ampliados de la Tabla 15 de Documentacion-CommandFlow
  (CRUD y clima por la consola web, como peticiones separadas).
- NOTIFICAR visible en la interfaz (GET /api/v1/notificaciones) y
  ENVIAR CORREO contra SMTP (con un servidor falso en las pruebas; el
  envío real a Mailpit se verifica con ``scripts/verificar_docker.sh``).
- Que las optimizaciones conservan el resultado observable.

La base de datos real es PostgreSQL, pero en este entorno no hay
servidor Postgres ni Docker: como en ``test_api_persistencia.py``, las
pruebas usan SQLite en memoria con una copia de las tablas adaptada
(JSONB -> JSON, BigInteger PK -> Integer, sin ``server_default`` con
cast ``::jsonb``). Los modelos y las consultas son los mismos; la
verificación contra PostgreSQL real y Mailpit real queda para
``scripts/verificar_docker.sh`` y el guion de demo (``docs/demo.md``).
"""

import copy
import smtplib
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
from app.ejecutor.motor import MotorIR
from app.ir import generar_ir, generar_ir_texto
from app.parser import parse_text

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


def _ejecutar(texto):
    """POST /api/v1/ejecutar como lo hace la consola web."""
    respuesta = cliente.post("/api/v1/ejecutar", json={"texto": texto})
    assert respuesta.status_code == 200, respuesta.text
    return respuesta.json()


def _estado_dispositivo(identificador):
    dispositivos = cliente.get("/api/v1/dispositivos").json()
    return next(d for d in dispositivos if d["id"] == identificador)


class _SMTPFalso:
    """Servidor SMTP de pruebas: registra lo que el motor le entrega.

    Sustituye a Mailpit en las pruebas: comprueba que el motor abre la
    conexión SMTP con el host/puerto de MAILPIT_HOST/MAILPIT_PORT y que
    entrega el mensaje, sin necesidad de Docker.
    """

    instancias = []

    def __init__(self, host, puerto, timeout=None):
        self.host = host
        self.puerto = puerto
        self.mensajes = []
        _SMTPFalso.instancias.append(self)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def send_message(self, mensaje):
        self.mensajes.append(mensaje)


@pytest.fixture
def smtp_falso(monkeypatch):
    """SMTP falso en lugar de Mailpit; registra host, puerto y mensajes."""
    _SMTPFalso.instancias.clear()
    monkeypatch.setattr(smtplib, "SMTP", _SMTPFalso)
    monkeypatch.setenv("MAILPIT_HOST", "mailpit-test")
    monkeypatch.setenv("MAILPIT_PORT", "1025")
    return _SMTPFalso


# ---------------------------------------------------------------------------
# Flujo completo consola -> API -> motor -> ejecutor -> panel
# ---------------------------------------------------------------------------


def test_flujo_completo_consola_api_motor_ejecutor_panel(db_semilla):
    cuerpo = _ejecutar("ENCENDER led1")
    assert cuerpo["success"] is True
    assert cuerpo["data"]["estado"] == "COMPLETADA"
    assert cuerpo["data"]["ir"] == ["SET_STATE led1 ON", "HALT"]
    assert cuerpo["data"]["persistencia"]["guardado"] is True
    ejecucion_id = cuerpo["data"]["id"]
    assert isinstance(ejecucion_id, int)

    # La ejecución y sus resultados quedaron en la DB.
    with _sesion(db_semilla) as db:
        ejecucion = db.query(Ejecucion).filter_by(id=ejecucion_id).one()
        assert ejecucion.texto == "ENCENDER led1"
        assert ejecucion.estado == "COMPLETADA"
        resultados = (
            db.query(ResultadoEjecucion).filter_by(ejecucion_id=ejecucion_id).all()
        )
        assert any(r.resultado == "OK" for r in resultados)
        assert db.query(Dispositivo).filter_by(identificador="led1").one().estado == "ENCENDIDO"

    # El panel (GET dispositivos) refleja el cambio...
    assert _estado_dispositivo("led1")["estado"] == "ENCENDIDO"
    # ...y el historial lo registra.
    ejecuciones = cliente.get("/api/v1/ejecuciones").json()["data"]
    assert len(ejecuciones) == 1
    assert ejecuciones[0]["texto"] == "ENCENDER led1"
    detalle = cliente.get(f"/api/v1/ejecuciones/{ejecucion_id}").json()["data"]
    assert detalle["ir"] == ["SET_STATE led1 ON", "HALT"]
    assert all(r["resultado"] == "OK" for r in detalle["resultados"])


# ---------------------------------------------------------------------------
# 13 pruebas funcionales obligatorias del docente (consigna, sección 16)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "texto,identificador,estado",
    [
        ("ENCENDER led1", "led1", "ENCENDIDO"),
        ("APAGAR led1", "led1", "APAGADO"),
        ("ACTIVAR alarma1", "alarma1", "ACTIVADA"),
        ("DESACTIVAR alarma1", "alarma1", "DESACTIVADA"),
    ],
)
def test_control_cambia_estado_y_panel(db_semilla, texto, identificador, estado):
    cuerpo = _ejecutar(texto)
    assert cuerpo["data"]["estado"] == "COMPLETADA"
    assert _estado_dispositivo(identificador)["estado"] == estado


def test_consultar_muestra_estado_actual(db_semilla):
    cuerpo = _ejecutar("CONSULTAR led1")
    assert cuerpo["data"]["estado"] == "COMPLETADA"
    assert any("led1 está APAGADO" in linea for linea in cuerpo["data"]["registro"])
    # Consultar no cambia nada.
    assert _estado_dispositivo("led1")["estado"] == "APAGADO"


def test_listar_dispositivos_muestra_los_5(db_semilla):
    cuerpo = _ejecutar("LISTAR DISPOSITIVOS")
    assert cuerpo["data"]["estado"] == "COMPLETADA"
    assert len(cuerpo["data"]["dispositivos"]) == 5
    for identificador in ("led1", "led2", "alarma1", "ventilador1", "clima1"):
        assert identificador in cuerpo["data"]["registro"]


def test_error_dispositivo_inexistente(db_semilla):
    respuesta = cliente.post("/api/v1/ejecutar", json={"texto": "ENCENDER dispositivo99"})
    assert respuesta.status_code == 422
    cuerpo = respuesta.json()
    assert cuerpo["success"] is False
    assert cuerpo["error"]["code"] == "SEM_DEVICE_NOT_FOUND"
    assert cuerpo["error"]["stage"] == "SEMANTIC"
    with _sesion(db_semilla) as db:
        assert db.query(Ejecucion).count() == 0


def test_error_operacion_incompatible(db_semilla):
    respuesta = cliente.post("/api/v1/ejecutar", json={"texto": "ENCENDER alarma1"})
    assert respuesta.status_code == 422
    assert respuesta.json()["error"]["code"] == "SEM_OPERATION_NOT_ALLOWED"


def test_error_sintactico(db_semilla):
    respuesta = cliente.post("/api/v1/ejecutar", json={"texto": "ENCENDER"})
    assert respuesta.status_code == 422
    cuerpo = respuesta.json()
    assert cuerpo["error"]["code"] == "SIN_INCOMPLETE_INSTRUCTION"
    assert cuerpo["error"]["stage"] == "SYNTACTIC"


def test_error_lexico(db_semilla):
    respuesta = cliente.post("/api/v1/ejecutar", json={"texto": "ENCENDER led1@"})
    assert respuesta.status_code == 422
    cuerpo = respuesta.json()
    assert cuerpo["error"]["code"] == "LEX_INVALID_CHARACTER"
    assert cuerpo["error"]["stage"] == "LEXICAL"


def test_notificar_registra_notificacion_visible_en_interfaz(db_semilla):
    cuerpo = _ejecutar('NOTIFICAR "Prueba"')
    assert cuerpo["data"]["estado"] == "COMPLETADA"
    assert cuerpo["data"]["notificaciones"] == ["Prueba"]

    # La notificación es visible en la interfaz: el Historial la lee de
    # GET /api/v1/notificaciones.
    respuesta = cliente.get("/api/v1/notificaciones")
    assert respuesta.status_code == 200
    notificaciones = respuesta.json()["data"]
    assert len(notificaciones) == 1
    assert notificaciones[0]["mensaje"] == "Prueba"
    assert notificaciones[0]["leida"] is False
    assert notificaciones[0]["ejecucion_id"] == cuerpo["data"]["id"]

    with _sesion(db_semilla) as db:
        fila = db.query(Notificacion).one()
        assert fila.mensaje == "Prueba"
        assert fila.ejecucion_id == cuerpo["data"]["id"]

    assert cliente.get("/api/v1/notificaciones?leida=false").json()["data"]
    assert cliente.get("/api/v1/notificaciones?leida=true").json()["data"] == []


def test_enviar_correo_llega_al_smtp(db_semilla, smtp_falso):
    cuerpo = _ejecutar('ENVIAR CORREO A "demo@local.test" MENSAJE "Prueba"')
    assert cuerpo["data"]["estado"] == "COMPLETADA"
    assert cuerpo["data"]["correos"] == [
        {"destinatario": "demo@local.test", "mensaje": "Prueba", "estado": "enviado"}
    ]

    # El motor abrió el SMTP del entorno y entregó el mensaje: es el
    # mismo camino que en Docker llega a Mailpit (MAILPIT_HOST=mailpit).
    assert len(smtp_falso.instancias) == 1
    servidor = smtp_falso.instancias[0]
    assert servidor.host == "mailpit-test"
    assert servidor.puerto == 1025
    assert len(servidor.mensajes) == 1
    mensaje = servidor.mensajes[0]
    assert mensaje["To"] == "demo@local.test"
    assert mensaje["Subject"] == "CommandFlow"
    assert "Prueba" in mensaje.get_content()


def test_enviar_correo_sin_mailpit_no_rompe_la_ejecucion(db_semilla, monkeypatch):
    """Sin servidor SMTP la ejecución sigue como parcial (criterio #7).

    El correo queda registrado como error y las instrucciones válidas
    anteriores se conservan: la API devuelve 200, no 500.
    """
    monkeypatch.setenv("MAILPIT_HOST", "localhost")
    monkeypatch.setenv("MAILPIT_PORT", "11025")  # nada escucha aquí
    cuerpo = _ejecutar(
        'ENCENDER led1\nENVIAR CORREO A "demo@local.test" MENSAJE "Prueba"'
    )
    assert cuerpo["data"]["estado"] == "CON_ERRORES"
    assert cuerpo["data"]["correos"][0]["estado"] == "error"
    assert "demo@local.test" in cuerpo["data"]["correos"][0]["destinatario"]
    # La instrucción válida anterior sí se ejecutó.
    assert _estado_dispositivo("led1")["estado"] == "ENCENDIDO"


def test_condicional_verdadera_ejecuta_y_falsa_salta(db_semilla):
    _ejecutar("ENCENDER led1")
    cuerpo = _ejecutar("SI led1 == ENCENDIDO ENTONCES APAGAR led1")
    assert cuerpo["data"]["estado"] == "COMPLETADA"
    assert cuerpo["data"]["ir"][2].startswith("JUMP_IF_FALSE")
    assert _estado_dispositivo("led1")["estado"] == "APAGADO"

    # Condición falsa: la instrucción no se ejecuta.
    cuerpo = _ejecutar("SI led1 == ENCENDIDO ENTONCES APAGAR led2")
    assert cuerpo["data"]["estado"] == "COMPLETADA"
    assert _estado_dispositivo("led2")["estado"] == "ENCENDIDO"


# ---------------------------------------------------------------------------
# Tabla 15 de Documentacion-CommandFlow: CRUD y clima por la consola web
# (cada paso es una petición separada, como lo hace la consola)
# ---------------------------------------------------------------------------


def test_tabla15_flujo_crud_y_clima_por_consola(db_semilla):
    cuerpo = _ejecutar('CREAR DISPOSITIVO clima2 TIPO CLIMA NOMBRE "Recámara"')
    assert cuerpo["data"]["estado"] == "COMPLETADA"
    clima2 = _estado_dispositivo("clima2")
    assert clima2["estado"] == "APAGADO"

    cuerpo = _ejecutar("CONSULTAR clima2")
    assert cuerpo["data"]["estado"] == "COMPLETADA"
    assert any("clima2 está APAGADO" in linea for linea in cuerpo["data"]["registro"])
    clima2 = _estado_dispositivo("clima2")
    assert clima2["tipo"] == "CLIMA"
    assert clima2["configuracion"] == {"temperatura": 24, "modo": "AUTOMATICO"}

    cuerpo = _ejecutar('ACTUALIZAR DISPOSITIVO clima2 UBICACION "Planta alta"')
    assert cuerpo["data"]["estado"] == "COMPLETADA"
    detalle = cliente.get("/api/v1/dispositivos/clima2").json()["data"]
    assert detalle["ubicacion"] == "Planta alta"

    cuerpo = _ejecutar("CONFIGURAR clima2 TEMPERATURA 24")
    assert cuerpo["data"]["estado"] == "COMPLETADA"
    detalle = cliente.get("/api/v1/dispositivos/clima2").json()["data"]
    assert detalle["configuracion"]["temperatura"] == 24

    cuerpo = _ejecutar("ENCENDER clima2")
    assert cuerpo["data"]["estado"] == "COMPLETADA"
    assert _estado_dispositivo("clima2")["estado"] == "ENCENDIDO"

    cuerpo = _ejecutar("ELIMINAR DISPOSITIVO clima2")
    assert cuerpo["data"]["estado"] == "COMPLETADA"
    assert "clima2" not in [d["id"] for d in cliente.get("/api/v1/dispositivos").json()]
    assert cliente.get("/api/v1/dispositivos/clima2").status_code == 404


def test_tabla15_encender_tras_eliminar_es_error_semantico(db_semilla):
    _ejecutar('CREAR DISPOSITIVO clima2 TIPO CLIMA NOMBRE "Recámara"')
    _ejecutar("ELIMINAR DISPOSITIVO clima2")
    respuesta = cliente.post("/api/v1/ejecutar", json={"texto": "ENCENDER clima2"})
    assert respuesta.status_code == 422
    assert respuesta.json()["error"]["code"] == "SEM_DEVICE_NOT_FOUND"


def test_tabla15_configurar_led_es_error_semantico(db_semilla):
    respuesta = cliente.post(
        "/api/v1/ejecutar", json={"texto": "CONFIGURAR led1 TEMPERATURA 24"}
    )
    assert respuesta.status_code == 422
    assert respuesta.json()["error"]["code"] == "SEM_OPERATION_NOT_ALLOWED"


def test_tabla15_crear_duplicado_es_error_semantico(db_semilla):
    respuesta = cliente.post(
        "/api/v1/ejecutar",
        json={"texto": 'CREAR DISPOSITIVO led1 TIPO LED NOMBRE "Duplicado"'},
    )
    assert respuesta.status_code == 422
    assert respuesta.json()["error"]["code"] == "SEM_DUPLICATE_DEVICE"


def test_tabla15_en_un_solo_programa(db_semilla):
    """La misma secuencia en un solo texto también funciona."""
    cuerpo = _ejecutar(
        'CREAR DISPOSITIVO clima2 TIPO CLIMA NOMBRE "Recámara"\n'
        "CONSULTAR clima2\n"
        'ACTUALIZAR DISPOSITIVO clima2 UBICACION "Planta alta"\n'
        "CONFIGURAR clima2 TEMPERATURA 24\n"
        "ENCENDER clima2\n"
        "ELIMINAR DISPOSITIVO clima2"
    )
    assert cuerpo["data"]["estado"] == "COMPLETADA"
    with _sesion(db_semilla) as db:
        clima2 = db.query(Dispositivo).filter_by(identificador="clima2").one()
        assert clima2.estado == "ENCENDIDO"
        assert clima2.activo is False
        assert clima2.ubicacion == "Planta alta"
        assert clima2.configuracion["temperatura"] == 24


# ---------------------------------------------------------------------------
# Las optimizaciones conservan el resultado observable (consigna, §16)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "texto",
    [
        "ENCENDER led1\nENCENDER led1",  # instrucción redundante
        "ENCENDER led1\nAPAGAR led1",  # asignación sobrescrita
        "CONFIGURAR clima1 TEMPERATURA 20\nCONFIGURAR clima1 TEMPERATURA 24",
    ],
)
def test_optimizacion_conserva_resultado(texto):
    ir_sin_optimizar = generar_ir(parse_text(texto))
    ir_optimizada = generar_ir_texto(texto)
    assert len(ir_optimizada) <= len(ir_sin_optimizar)

    base = [dict(d) for d in DISPOSITIVOS]
    sin_opt = MotorIR(
        [dict(d) for d in base], enviar_correo=lambda dest, msg: None
    ).ejecutar(ir_sin_optimizar)
    con_opt = MotorIR(
        [dict(d) for d in base], enviar_correo=lambda dest, msg: None
    ).ejecutar(ir_optimizada)
    assert sin_opt["dispositivos_todos"] == con_opt["dispositivos_todos"]
    assert sin_opt["correos"] == con_opt["correos"]
    assert sin_opt["notificaciones"] == con_opt["notificaciones"]
