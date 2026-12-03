"""Pruebas de punta a punta del motor de lenguaje (issue #5).

Cubren los 20 casos funcionales del documento del proyecto: los 11 casos
obligatorios del docente y los 9 escenarios ampliados de la Tabla 15.

Las pruebas entran por el texto y verifican la IR ya optimizada o el error
exacto del contrato (``stage``, ``line``, ``column``, ``code``, ``message``).
Para los escenarios de CRUD se usa la tabla de trabajo del analizador
semántico, que modela el alta, la actualización y la eliminación lógica.
El cambio efectivo de estado de un dispositivo lo aplica el ejecutor
(issue #7); aquí se verifica la instrucción ``SET_STATE`` que lo produce.
"""

import pytest

from app.ir import generar_ir, generar_ir_texto
from app.lexer import LEX_INVALID_CHARACTER, LexerError
from app.parser import (
    SIN_INCOMPLETE_INSTRUCTION,
    ParserError,
    parse_text,
)
from app.semantico import (
    SEM_DEVICE_NOT_FOUND,
    SEM_DUPLICATE_DEVICE,
    SEM_OPERATION_NOT_ALLOWED,
    STAGE_SEMANTIC,
    AnalizadorSemantico,
    SemanticError,
)

#: Programa mínimo que crea el clima usado por los escenarios 12 a 18.
CREAR_CLIMA2 = 'CREAR DISPOSITIVO clima2 TIPO CLIMA NOMBRE "Recámara"'

#: Secuencia completa de la Tabla 15 sobre el mismo dispositivo.
SECUENCIA_CLIMA2 = (
    f"{CREAR_CLIMA2}\n"
    "CONSULTAR clima2\n"
    'ACTUALIZAR DISPOSITIVO clima2 UBICACION "Planta alta"\n'
    "CONFIGURAR clima2 TEMPERATURA 24\n"
    "ENCENDER clima2\n"
    "ELIMINAR DISPOSITIVO clima2"
)


def _ir(texto: str) -> list[str]:
    """IR optimizada que consume el ejecutor."""
    return generar_ir_texto(texto)


def _error(texto: str, tipo: type[Exception]) -> Exception:
    """Ejecuta el pipeline y devuelve el primer error de la fase indicada."""
    with pytest.raises(tipo) as excinfo:
        generar_ir_texto(texto)
    return excinfo.value


def _analizador(texto: str) -> AnalizadorSemantico:
    """Valida ``texto`` y devuelve el analizador con su tabla de trabajo."""
    analizador = AnalizadorSemantico()
    analizador.validar(parse_text(texto))
    return analizador


def _clima2(analizador: AnalizadorSemantico):
    dispositivo = analizador.tabla.obtener("clima2")
    assert dispositivo is not None
    return dispositivo


# ---------------------------------------------------------------------------
# Casos del documento del docente (1-11)
# ---------------------------------------------------------------------------


def test_caso_01_encender_genera_set_state_on():
    assert _ir("ENCENDER led1") == ["SET_STATE led1 ON", "HALT"]


def test_caso_02_apagar_genera_set_state_off():
    assert _ir("APAGAR led1") == ["SET_STATE led1 OFF", "HALT"]


def test_caso_03_activar_genera_set_state_on():
    assert _ir("ACTIVAR alarma1") == ["SET_STATE alarma1 ON", "HALT"]


def test_caso_04_desactivar_genera_set_state_off():
    assert _ir("DESACTIVAR alarma1") == ["SET_STATE alarma1 OFF", "HALT"]


def test_caso_05_consultar_genera_get_state():
    assert _ir("CONSULTAR led1") == ["GET_STATE led1", "HALT"]


def test_caso_06_listar_genera_list_devices():
    assert _ir("LISTAR DISPOSITIVOS") == ["LIST_DEVICES", "HALT"]


def test_caso_07_dispositivo_inexistente_reporta_error_exacto():
    error = _error("ENCENDER dispositivo99", SemanticError)

    assert error.code == SEM_DEVICE_NOT_FOUND
    assert error.to_dict() == {
        "stage": STAGE_SEMANTIC,
        "line": 1,
        "column": 1,
        "code": SEM_DEVICE_NOT_FOUND,
        "message": (
            "El dispositivo 'dispositivo99' no existe o no está activo"
        ),
    }


def test_caso_08_operacion_incompatible_reporta_error_exacto():
    error = _error("ENCENDER alarma1", SemanticError)

    assert error.code == SEM_OPERATION_NOT_ALLOWED
    assert error.to_dict() == {
        "stage": STAGE_SEMANTIC,
        "line": 1,
        "column": 1,
        "code": SEM_OPERATION_NOT_ALLOWED,
        "message": (
            "La operación ENCENDER no está permitida para el dispositivo "
            "'alarma1' de tipo ALARMA"
        ),
    }


def test_caso_09_instruccion_incompleta_reporta_error_exacto():
    error = _error("ENCENDER", ParserError)

    assert error.code == SIN_INCOMPLETE_INSTRUCTION
    assert error.to_dict() == {
        "stage": "SYNTACTIC",
        "line": 1,
        "column": 9,
        "code": SIN_INCOMPLETE_INSTRUCTION,
        "message": (
            "Instrucción incompleta: Se esperaba un identificador de "
            "dispositivo"
        ),
    }


def test_caso_10_caracter_invalido_reporta_error_exacto():
    error = _error("ENCENDER led1@", LexerError)

    assert error.code == LEX_INVALID_CHARACTER
    assert error.error.message == "Carácter '@' no reconocido"
    assert error.to_dict() == {
        "stage": "LEXICAL",
        "line": 1,
        "column": 14,
        "code": LEX_INVALID_CHARACTER,
        "message": "Carácter '@' no reconocido",
    }


def test_caso_11_condicional_genera_control_de_flujo():
    texto = "SI led1 == ENCENDIDO ENTONCES APAGAR led1"
    esperado = [
        "GET_STATE led1 -> t1",
        "COMPARE t1 == ON -> t2",
        "JUMP_IF_FALSE t2 L1",
        "SET_STATE led1 OFF",
        "L1:",
        "HALT",
    ]

    # Se comprueba la traducción cruda para ver temporales y etiqueta.
    assert generar_ir(parse_text(texto)) == esperado
    assert _ir(texto) == esperado


# ---------------------------------------------------------------------------
# Escenarios funcionales ampliados (12-20)
# ---------------------------------------------------------------------------


def test_caso_12_crear_clima2_lo_registra_apagado_y_activo():
    analizador = _analizador(CREAR_CLIMA2)
    dispositivo = _clima2(analizador)

    assert dispositivo.tipo == "CLIMA"
    assert dispositivo.estado == "APAGADO"
    assert dispositivo.activo is True
    assert dispositivo.configuracion == {
        "temperatura": 24,
        "modo": "AUTOMATICO",
    }
    assert _ir(CREAR_CLIMA2) == [
        'CREATE_DEVICE clima2 CLIMA "Recámara"',
        "HALT",
    ]


def test_caso_13_consultar_clima2_expone_tipo_estado_y_configuracion():
    texto = f"{CREAR_CLIMA2}\nCONSULTAR clima2"
    dispositivo = _clima2(_analizador(texto))

    assert dispositivo.tipo == "CLIMA"
    assert dispositivo.estado == "APAGADO"
    assert dispositivo.configuracion == {
        "temperatura": 24,
        "modo": "AUTOMATICO",
    }
    assert _ir(texto) == [
        'CREATE_DEVICE clima2 CLIMA "Recámara"',
        "GET_STATE clima2",
        "HALT",
    ]


def test_caso_14_actualizar_ubicacion_de_clima2():
    texto = (
        f"{CREAR_CLIMA2}\n"
        'ACTUALIZAR DISPOSITIVO clima2 UBICACION "Planta alta"'
    )
    dispositivo = _clima2(_analizador(texto))

    assert dispositivo.ubicacion == "Planta alta"
    assert _ir(texto) == [
        'CREATE_DEVICE clima2 CLIMA "Recámara"',
        'UPDATE_DEVICE clima2 UBICACION "Planta alta"',
        "HALT",
    ]


def test_caso_15_configurar_temperatura_de_clima2():
    texto = f"{CREAR_CLIMA2}\nCONFIGURAR clima2 TEMPERATURA 24"
    dispositivo = _clima2(_analizador(texto))

    assert dispositivo.configuracion == {
        "temperatura": 24,
        "modo": "AUTOMATICO",
    }
    assert _ir(texto) == [
        'CREATE_DEVICE clima2 CLIMA "Recámara"',
        "SET_PROPERTY clima2 TEMPERATURA 24",
        "HALT",
    ]


def test_caso_16_encender_clima2_emite_set_state_on():
    texto = f"{CREAR_CLIMA2}\nENCENDER clima2"

    # El ejecutor (issue #7) aplica la instrucción y deja el estado en
    # ENCENDIDO; el motor debe emitir exactamente SET_STATE clima2 ON.
    assert _ir(texto) == [
        'CREATE_DEVICE clima2 CLIMA "Recámara"',
        "SET_STATE clima2 ON",
        "HALT",
    ]


def test_caso_17_eliminar_clima2_lo_marca_inactivo():
    texto = f"{CREAR_CLIMA2}\nELIMINAR DISPOSITIVO clima2"
    dispositivo = _clima2(_analizador(texto))

    assert dispositivo.activo is False
    assert _ir(texto) == [
        'CREATE_DEVICE clima2 CLIMA "Recámara"',
        "DELETE_DEVICE clima2",
        "HALT",
    ]


def test_caso_18_encender_clima2_eliminado_reporta_error_exacto():
    texto = f"{SECUENCIA_CLIMA2}\nENCENDER clima2"
    error = _error(texto, SemanticError)

    assert error.code == SEM_DEVICE_NOT_FOUND
    assert error.to_dict() == {
        "stage": STAGE_SEMANTIC,
        "line": 7,
        "column": 1,
        "code": SEM_DEVICE_NOT_FOUND,
        "message": "El dispositivo 'clima2' no existe o no está activo",
    }


def test_caso_19_configurar_led1_reporta_error_exacto():
    error = _error("CONFIGURAR led1 TEMPERATURA 24", SemanticError)

    assert error.code == SEM_OPERATION_NOT_ALLOWED
    assert error.to_dict() == {
        "stage": STAGE_SEMANTIC,
        "line": 1,
        "column": 1,
        "code": SEM_OPERATION_NOT_ALLOWED,
        "message": (
            "La operación CONFIGURAR solo está permitida para dispositivos "
            "CLIMA; 'led1' es LED"
        ),
    }


def test_caso_20_crear_led1_duplicado_reporta_error_exacto():
    texto = 'CREAR DISPOSITIVO led1 TIPO LED NOMBRE "Duplicado"'
    error = _error(texto, SemanticError)

    assert error.code == SEM_DUPLICATE_DEVICE
    assert error.to_dict() == {
        "stage": STAGE_SEMANTIC,
        "line": 1,
        "column": 1,
        "code": SEM_DUPLICATE_DEVICE,
        "message": "El dispositivo 'led1' ya existe",
    }


# ---------------------------------------------------------------------------
# Secuencia completa de la Tabla 15
# ---------------------------------------------------------------------------


def test_secuencia_completa_de_clima2_genera_todos_los_efectos():
    assert _ir(SECUENCIA_CLIMA2) == [
        'CREATE_DEVICE clima2 CLIMA "Recámara"',
        "GET_STATE clima2",
        'UPDATE_DEVICE clima2 UBICACION "Planta alta"',
        "SET_PROPERTY clima2 TEMPERATURA 24",
        "SET_STATE clima2 ON",
        "DELETE_DEVICE clima2",
        "HALT",
    ]


def test_secuencia_completa_de_clima2_deja_el_dispositivo_inactivo():
    dispositivo = _clima2(_analizador(SECUENCIA_CLIMA2))

    assert dispositivo.activo is False
    assert dispositivo.ubicacion == "Planta alta"
    assert dispositivo.configuracion == {
        "temperatura": 24,
        "modo": "AUTOMATICO",
    }
