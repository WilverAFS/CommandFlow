"""Pruebas del ejecutor (issue #7).

Cubren los 5 criterios de aceptación del issue, más la transacción
parcial y la eliminación lógica, y el cableado de POST /api/v1/ejecutar.

Los tests del motor usan la IR real que genera `generar_ir_texto`
(develop); el caso de transacción parcial usa IR directa, porque ahí
lo que se verifica es que el ejecutor no aborte ante una línea
inválida aunque el semántico ya no esté en el camino.
"""

import copy

import pytest
from fastapi.testclient import TestClient

from app.dispositivos import DISPOSITIVOS, listar_dispositivos
from app.ejecutor.motor import MotorIR
from app.ir import generar_ir_texto
from app.main import app

cliente = TestClient(app)


@pytest.fixture
def inicial():
    return listar_dispositivos()


@pytest.fixture(autouse=True)
def _restaurar_dispositivos():
    copia = copy.deepcopy(DISPOSITIVOS)
    yield
    DISPOSITIVOS[:] = copia


def _estado(resultado, id_):
    return next(d for d in resultado["dispositivos_todos"] if d["id"] == id_)


def _ir(texto):
    return generar_ir_texto(texto)


# ---------------------------------------------------------------------------
# Criterios de aceptación del issue #7
# ---------------------------------------------------------------------------


def test_set_state_led1_on_deja_led1_encendido(inicial):
    resultado = MotorIR(inicial).ejecutar(_ir("ENCENDER led1"))

    assert resultado["estado"] == "SUCCESS"
    assert _estado(resultado, "led1")["estado"] == "ENCENDIDO"


def test_condicional_solo_ejecuta_si_la_condicion_es_verdadera(inicial):
    # led1 apagado: la condición es falsa y no se apaga (ya está apagado,
    # pero lo importante es que no hay efecto: sigue APAGADO).
    resultado = MotorIR(inicial).ejecutar(
        _ir("SI led1 == ENCENDIDO ENTONCES APAGAR led1")
    )
    assert _estado(resultado, "led1")["estado"] == "APAGADO"

    # led1 encendido: la condición es verdadera y sí se apaga.
    resultado = MotorIR(inicial).ejecutar(
        ["SET_STATE led1 ON", *_ir("SI led1 == ENCENDIDO ENTONCES APAGAR led1")]
    )
    assert _estado(resultado, "led1")["estado"] == "APAGADO"
    assert resultado["estado"] == "SUCCESS"


def test_configurar_clima1_temperatura_24(inicial):
    resultado = MotorIR(inicial).ejecutar(_ir("CONFIGURAR clima1 TEMPERATURA 24"))

    clima1 = _estado(resultado, "clima1")
    assert clima1["configuracion"]["temperatura"] == 24
    assert isinstance(clima1["configuracion"]["temperatura"], int)


def test_crear_clima2_registra_el_dispositivo_apagado(inicial):
    resultado = MotorIR(inicial).ejecutar(
        _ir('CREAR DISPOSITIVO clima2 TIPO CLIMA NOMBRE "Recámara"')
    )

    clima2 = _estado(resultado, "clima2")
    assert clima2["estado"] == "APAGADO"
    assert clima2["activo"] is True
    assert clima2["configuracion"] == {"temperatura": 24, "modo": "AUTOMATICO"}


def test_enviar_correo_queda_registrado(inicial):
    enviados = []
    motor = MotorIR(inicial, enviar_correo=lambda dest, msg: enviados.append((dest, msg)))

    resultado = motor.ejecutar(
        _ir('ENVIAR CORREO A "usuario@ejemplo.com" MENSAJE "Hola"')
    )

    # En pruebas el envío se inyecta: lo que se verifica es que el
    # ejecutor lo registra. El envío SMTP real a Mailpit (localhost:1025)
    # es del issue #11; sin Mailpit, el motor registra el error y sigue.
    assert enviados == [("usuario@ejemplo.com", "Hola")]
    assert resultado["correos"][0]["estado"] == "enviado"
    assert "Email enviado a usuario@ejemplo.com" in resultado["registro"]


# ---------------------------------------------------------------------------
# Transacción por instrucción y eliminación lógica
# ---------------------------------------------------------------------------


def test_transaccion_parcial_conserva_las_lineas_validas(inicial):
    resultado = MotorIR(inicial).ejecutar(
        [
            "SET_STATE led1 ON",
            "SET_STATE dispositivo99 ON",
            "SET_STATE led2 OFF",
            "HALT",
        ]
    )

    assert resultado["estado"] == "PARTIAL"
    assert _estado(resultado, "led1")["estado"] == "ENCENDIDO"
    assert _estado(resultado, "led2")["estado"] == "APAGADO"
    assert len(resultado["errores"]) == 1
    assert resultado["errores"][0]["instruccion"] == "SET_STATE dispositivo99 ON"
    assert [r["resultado"] for r in resultado["resultados"]] == [
        "OK",
        "ERROR",
        "OK",
        "OK",
    ]


def test_eliminar_dispositivo_es_eliminacion_logica(inicial):
    resultado = MotorIR(inicial).ejecutar(_ir("ELIMINAR DISPOSITIVO led2"))

    led2 = _estado(resultado, "led2")
    assert led2["activo"] is False
    # LIST_DEVICES y la lista de dispositivos solo incluyen activos.
    assert "led2" not in [d["id"] for d in resultado["dispositivos"]]

    resultado2 = MotorIR(resultado["dispositivos_todos"]).ejecutar(["LIST_DEVICES", "HALT"])
    assert "led2" not in resultado2["registro"]


def test_notificar_registra_la_notificacion(inicial):
    resultado = MotorIR(inicial).ejecutar(_ir('NOTIFICAR "Temperatura ajustada"'))

    assert resultado["notificaciones"] == ["Temperatura ajustada"]
    assert "Temperatura ajustada" in resultado["registro"]


# ---------------------------------------------------------------------------
# Cableado en POST /api/v1/ejecutar
# ---------------------------------------------------------------------------


def test_post_ejecutar_encender_led1():
    respuesta = cliente.post("/api/v1/ejecutar", json={"texto": "ENCENDER led1"})

    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["success"] is True
    assert cuerpo["data"]["estado"] == "COMPLETADA"
    assert cuerpo["data"]["ir"] == ["SET_STATE led1 ON", "HALT"]
    # El estado persiste: el siguiente GET lo refleja.
    dispositivos = cliente.get("/api/v1/dispositivos").json()
    led1 = next(d for d in dispositivos if d["id"] == "led1")
    assert led1["estado"] == "ENCENDIDO"


def test_post_ejecutar_acepta_comando_y_error_semantico_es_422():
    respuesta = cliente.post("/api/v1/ejecutar", json={"comando": "ENCENDER led1"})
    assert respuesta.status_code == 200

    respuesta = cliente.post(
        "/api/v1/ejecutar", json={"comando": "ENCENDER dispositivo99"}
    )
    assert respuesta.status_code == 422
    cuerpo = respuesta.json()
    assert cuerpo["success"] is False
    assert cuerpo["error"]["code"] == "SEM_DEVICE_NOT_FOUND"
    assert cuerpo["error"]["stage"] == "SEMANTIC"
