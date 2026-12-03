"""Pruebas de la tabla de símbolos y del analizador semántico (issue #3)."""

from dataclasses import FrozenInstanceError

import pytest

from app.lexer import LexerError
from app.parser import (
    ConfigureClimate,
    ParserError,
    UpdateDevice,
    parse_text,
)
from app.semantico import (
    AnalizadorSemantico,
    SEM_DEVICE_NOT_FOUND,
    SEM_DEVICE_REQUIRED,
    SEM_DUPLICATE_DEVICE,
    SEM_INVALID_CLIMATE_MODE,
    SEM_INVALID_TEMPERATURE,
    SEM_OPERATION_NOT_ALLOWED,
    SEM_PROTECTED_FIELD,
    SEM_STATE_TYPE_MISMATCH,
    STAGE_SEMANTIC,
    SemanticError,
    tabla_inicial,
    validar,
    validar_texto,
)


def _error(texto: str) -> SemanticError:
    with pytest.raises(SemanticError) as excinfo:
        validar_texto(texto)
    return excinfo.value


def _valida(texto: str) -> None:
    assert validar_texto(texto) is None


# ---------------------------------------------------------------------------
# Tabla de símbolos inicial
# ---------------------------------------------------------------------------


def test_tabla_inicial_tiene_los_cinco_dispositivos():
    tabla = tabla_inicial()

    assert len(tabla) == 5
    assert tabla.identificadores == (
        "led1",
        "led2",
        "alarma1",
        "ventilador1",
        "clima1",
    )


def test_tabla_inicial_coincide_con_el_seed():
    tabla = tabla_inicial()

    esperado = {
        "led1": ("LED", "APAGADO", "sala"),
        "led2": ("LED", "ENCENDIDO", "cocina"),
        "alarma1": ("ALARMA", "ACTIVADA", "acceso"),
        "ventilador1": ("VENTILADOR", "APAGADO", "estudio"),
        "clima1": ("CLIMA", "APAGADO", None),
    }
    for identificador, (tipo, estado, ubicacion) in esperado.items():
        dispositivo = tabla.obtener(identificador)
        assert dispositivo is not None
        assert dispositivo.tipo == tipo
        assert dispositivo.estado == estado
        assert dispositivo.ubicacion == ubicacion
        assert dispositivo.activo is True

    assert tabla.obtener("led1").operaciones == (
        "ENCENDER",
        "APAGAR",
        "CONSULTAR",
    )
    assert tabla.obtener("alarma1").operaciones == (
        "ACTIVAR",
        "DESACTIVAR",
        "CONSULTAR",
    )
    assert tabla.obtener("clima1").operaciones == (
        "ENCENDER",
        "APAGAR",
        "CONSULTAR",
        "CONFIGURAR",
    )
    assert tabla.obtener("clima1").configuracion == {
        "temperatura": 24,
        "modo": "AUTOMATICO",
    }


def test_tabla_inicial_es_independiente_entre_llamadas():
    primera = tabla_inicial()
    segunda = tabla_inicial()

    primera.marcar_inactivo("led1")
    assert primera.obtener("led1").activo is False
    assert segunda.obtener("led1").activo is True


def test_dispositivo_es_inmutable():
    dispositivo = tabla_inicial().obtener("led1")
    with pytest.raises(FrozenInstanceError):
        dispositivo.estado = "ENCENDIDO"


# ---------------------------------------------------------------------------
# Criterios de aceptación
# ---------------------------------------------------------------------------


def test_encender_dispositivo_inexistente_reporta_error():
    error = _error("ENCENDER dispositivo99")

    assert error.code == SEM_DEVICE_NOT_FOUND
    assert error.stage == STAGE_SEMANTIC
    assert (error.line, error.column) == (1, 1)
    assert "dispositivo99" in error.message


def test_encender_alarma_reporta_operacion_incompatible():
    error = _error("ENCENDER alarma1")

    assert error.code == SEM_OPERATION_NOT_ALLOWED
    assert "ALARMA" in error.message
    assert "ENCENDER" in error.message


def test_crear_dispositivo_duplicado_reporta_error():
    error = _error(
        'CREAR DISPOSITIVO led1 TIPO LED NOMBRE "Duplicado"'
    )

    assert error.code == SEM_DUPLICATE_DEVICE
    assert "led1" in error.message


def test_configurar_temperatura_fuera_de_rango_reporta_error():
    error = _error("CONFIGURAR clima1 TEMPERATURA 40")

    assert error.code == SEM_INVALID_TEMPERATURE
    assert "16" in error.message
    assert "30" in error.message


def test_configurar_led_reporta_operacion_incompatible():
    error = _error("CONFIGURAR led1 TEMPERATURA 24")

    assert error.code == SEM_OPERATION_NOT_ALLOWED
    assert "CLIMA" in error.message
    assert "LED" in error.message


def test_encender_led_es_valido():
    _valida("ENCENDER led1")


# ---------------------------------------------------------------------------
# Formato del error
# ---------------------------------------------------------------------------


def test_error_semantico_tiene_el_formato_del_contrato():
    error = _error("ENCENDER dispositivo99")

    assert error.to_dict() == {
        "stage": "SEMANTIC",
        "line": 1,
        "column": 1,
        "code": SEM_DEVICE_NOT_FOUND,
        "message": error.message,
    }


def test_error_usa_la_linea_y_columna_del_nodo():
    error = _error("ENCENDER led1\nCONFIGURAR led1 TEMPERATURA 24")

    assert error.code == SEM_OPERATION_NOT_ALLOWED
    assert (error.line, error.column) == (2, 1)


def test_la_validacion_se_detiene_en_el_primer_error():
    error = _error(
        "ENCENDER dispositivo99\n"
        "ENCENDER alarma1"
    )

    assert error.code == SEM_DEVICE_NOT_FOUND
    assert "dispositivo99" in error.message


def test_error_lexico_se_propaga_sin_validar():
    with pytest.raises(LexerError):
        validar_texto("ENCENDER led1@")


def test_error_sintactico_se_propaga_sin_validar():
    with pytest.raises(ParserError):
        validar_texto("ENCENDER")


# ---------------------------------------------------------------------------
# Controles y consultas
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "texto",
    [
        "ENCENDER led1",
        "APAGAR led1",
        "ENCENDER led2",
        "APAGAR led2",
        "ENCENDER ventilador1",
        "APAGAR ventilador1",
        "ENCENDER clima1",
        "APAGAR clima1",
        "ACTIVAR alarma1",
        "DESACTIVAR alarma1",
    ],
)
def test_controles_compatibles_son_validos(texto):
    _valida(texto)


@pytest.mark.parametrize(
    "texto",
    [
        "ACTIVAR led1",
        "DESACTIVAR led1",
        "ACTIVAR ventilador1",
        "DESACTIVAR ventilador1",
        "ACTIVAR clima1",
        "DESACTIVAR clima1",
        "ENCENDER alarma1",
        "APAGAR alarma1",
    ],
)
def test_controles_incompatibles_reportan_error(texto):
    error = _error(texto)
    assert error.code == SEM_OPERATION_NOT_ALLOWED


@pytest.mark.parametrize(
    "texto",
    [
        "CONSULTAR led1",
        "CONSULTAR led2",
        "CONSULTAR alarma1",
        "CONSULTAR ventilador1",
        "CONSULTAR clima1",
    ],
)
def test_consultar_cualquier_dispositivo_activo_es_valido(texto):
    _valida(texto)


def test_consultar_dispositivo_inexistente_reporta_error():
    error = _error("CONSULTAR dispositivo99")

    assert error.code == SEM_DEVICE_NOT_FOUND


# ---------------------------------------------------------------------------
# Condicional
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "texto",
    [
        "SI led1 == APAGADO ENTONCES ENCENDER led1",
        "SI led2 == ENCENDIDO ENTONCES APAGAR led2",
        "SI alarma1 == ACTIVADA ENTONCES DESACTIVAR alarma1",
        "SI ventilador1 == APAGADO ENTONCES ENCENDER ventilador1",
        "SI clima1 == APAGADO ENTONCES CONFIGURAR clima1 TEMPERATURA 22",
    ],
)
def test_condicionales_validos(texto):
    _valida(texto)


@pytest.mark.parametrize(
    "texto",
    [
        "SI alarma1 == ENCENDIDO ENTONCES APAGAR alarma1",
        "SI alarma1 == APAGADO ENTONCES APAGAR alarma1",
        "SI led1 == ACTIVADA ENTONCES APAGAR led1",
        "SI led1 == DESACTIVADA ENTONCES APAGAR led1",
    ],
)
def test_estado_incompatible_con_el_tipo_reporta_error(texto):
    error = _error(texto)

    assert error.code == SEM_STATE_TYPE_MISMATCH
    assert (error.line, error.column) == (1, 4)


def test_condicional_con_dispositivo_inexistente_reporta_error():
    error = _error(
        "SI dispositivo99 == ENCENDIDO ENTONCES APAGAR led1"
    )

    assert error.code == SEM_DEVICE_NOT_FOUND
    assert "dispositivo99" in error.message


def test_condicional_valida_la_instruccion_de_la_accion():
    error = _error("SI led1 == APAGADO ENTONCES ACTIVAR led1")

    assert error.code == SEM_OPERATION_NOT_ALLOWED


# ---------------------------------------------------------------------------
# CRUD de dispositivos
# ---------------------------------------------------------------------------


def test_crear_dispositivo_nuevo_es_valido():
    _valida(
        'CREAR DISPOSITIVO clima2 TIPO CLIMA NOMBRE "Recámara" '
        'UBICACION "Planta alta"'
    )


def test_crear_registra_configuracion_inicial_de_clima():
    analizador = AnalizadorSemantico()
    analizador.validar(
        parse_text(
            'CREAR DISPOSITIVO clima2 TIPO CLIMA NOMBRE "Recámara"'
        )
    )

    dispositivo = analizador.tabla.obtener("clima2")
    assert dispositivo is not None
    assert dispositivo.activo is True
    assert dispositivo.estado == "APAGADO"
    assert dispositivo.ubicacion is None
    assert dispositivo.configuracion == {
        "temperatura": 24,
        "modo": "AUTOMATICO",
    }


def test_crear_alarma_empieza_desactivada():
    analizador = AnalizadorSemantico()
    analizador.validar(
        parse_text(
            'CREAR DISPOSITIVO alarma2 TIPO ALARMA NOMBRE "Patio"'
        )
    )

    assert analizador.tabla.obtener("alarma2").estado == "DESACTIVADA"


def test_crear_seguido_de_encender_el_nuevo_es_valido():
    _valida(
        'CREAR DISPOSITIVO clima2 TIPO CLIMA NOMBRE "Recámara"\n'
        "ENCENDER clima2\n"
        "CONFIGURAR clima2 TEMPERATURA 22"
    )


def test_eliminar_seguido_de_operar_el_mismo_reporta_error():
    error = _error(
        'CREAR DISPOSITIVO clima2 TIPO CLIMA NOMBRE "Recámara"\n'
        "ELIMINAR DISPOSITIVO clima2\n"
        "ENCENDER clima2"
    )

    assert error.code == SEM_DEVICE_NOT_FOUND
    assert "clima2" in error.message
    assert (error.line, error.column) == (3, 1)


def test_eliminar_dispositivo_inexistente_reporta_device_required():
    error = _error("ELIMINAR DISPOSITIVO clima9")

    assert error.code == SEM_DEVICE_REQUIRED


def test_actualizar_dispositivo_inexistente_reporta_device_required():
    error = _error('ACTUALIZAR DISPOSITIVO clima9 NOMBRE "X"')

    assert error.code == SEM_DEVICE_REQUIRED


def test_actualizar_nombre_es_valido():
    _valida('ACTUALIZAR DISPOSITIVO clima1 NOMBRE "Clima sala"')


def test_actualizar_ubicacion_es_valido():
    _valida('ACTUALIZAR DISPOSITIVO led1 UBICACION "Comedor"')


def test_actualizar_aplica_el_cambio_en_la_tabla_de_trabajo():
    analizador = AnalizadorSemantico()
    analizador.validar(
        parse_text('ACTUALIZAR DISPOSITIVO led1 NOMBRE "Sala principal"')
    )

    assert analizador.tabla.obtener("led1").nombre == "Sala principal"


def test_eliminar_marca_inactivo_en_la_tabla_de_trabajo():
    analizador = AnalizadorSemantico()
    analizador.validar(parse_text("ELIMINAR DISPOSITIVO led1"))

    dispositivo = analizador.tabla.obtener("led1")
    assert dispositivo is not None
    assert dispositivo.activo is False


def test_actualizar_campo_protegido_es_guardia_del_analizador():
    nodo = UpdateDevice("led1", "TIPO", "LED", 1, 1)

    with pytest.raises(SemanticError) as excinfo:
        validar(nodo)

    error = excinfo.value
    assert error.code == SEM_PROTECTED_FIELD
    assert (error.line, error.column) == (1, 1)


def test_actualizar_estado_es_guardia_del_analizador():
    nodo = UpdateDevice("led1", "ESTADO", "ENCENDIDO", 1, 1)

    with pytest.raises(SemanticError) as excinfo:
        validar(nodo)

    assert excinfo.value.code == SEM_PROTECTED_FIELD


# ---------------------------------------------------------------------------
# Configuración de clima
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("temperatura", [16, 20, 24, 30])
def test_temperatura_en_rango_es_valida(temperatura):
    _valida(f"CONFIGURAR clima1 TEMPERATURA {temperatura}")


@pytest.mark.parametrize("temperatura", [0, 15, 31, 40, 100])
def test_temperatura_fuera_de_rango_reporta_error(temperatura):
    error = _error(f"CONFIGURAR clima1 TEMPERATURA {temperatura}")

    assert error.code == SEM_INVALID_TEMPERATURE


@pytest.mark.parametrize("modo", ["FRIO", "VENTILACION", "AUTOMATICO"])
def test_modos_del_catalogo_son_validos(modo):
    _valida(f"CONFIGURAR clima1 MODO {modo}")


def test_modo_invalido_es_guardia_del_analizador():
    nodo = ConfigureClimate("clima1", "MODO", "CALOR", 1, 1)

    with pytest.raises(SemanticError) as excinfo:
        validar(nodo)

    error = excinfo.value
    assert error.code == SEM_INVALID_CLIMATE_MODE
    assert "CALOR" in error.message


def test_configurar_dispositivo_inexistente_reporta_error():
    error = _error("CONFIGURAR clima9 TEMPERATURA 24")

    assert error.code == SEM_DEVICE_NOT_FOUND


def test_configurar_actualiza_la_configuracion_en_la_tabla_de_trabajo():
    analizador = AnalizadorSemantico()
    analizador.validar(
        parse_text(
            "CONFIGURAR clima1 TEMPERATURA 28\n"
            "CONFIGURAR clima1 MODO FRIO"
        )
    )

    configuracion = analizador.tabla.obtener("clima1").configuracion
    assert configuracion == {"temperatura": 28, "modo": "FRIO"}


def test_eliminar_clima_y_configurarlo_reporta_no_encontrado():
    error = _error(
        "ELIMINAR DISPOSITIVO clima1\n"
        "CONFIGURAR clima1 TEMPERATURA 24"
    )

    assert error.code == SEM_DEVICE_NOT_FOUND
    assert (error.line, error.column) == (2, 1)


# ---------------------------------------------------------------------------
# Instrucciones sin dispositivos
# ---------------------------------------------------------------------------


def test_instrucciones_sin_dispositivos_son_validas():
    _valida(
        "LISTAR DISPOSITIVOS\n"
        'NOTIFICAR "Hola"\n'
        'ENVIAR CORREO A "demo@local.test" MENSAJE "Prueba"'
    )


# ---------------------------------------------------------------------------
# Programa completo y API pública
# ---------------------------------------------------------------------------


def test_programa_completo_valido():
    texto = (
        'CREAR DISPOSITIVO alarma2 TIPO ALARMA NOMBRE "Patio"\n'
        "ACTIVAR alarma2\n"
        "ACTIVAR alarma1\n"
        "SI alarma2 == ACTIVADA ENTONCES DESACTIVAR alarma2\n"
        "ENCENDER led1\n"
        "CONFIGURAR clima1 TEMPERATURA 22\n"
        "CONFIGURAR clima1 MODO VENTILACION\n"
        "SI clima1 == APAGADO ENTONCES ENCENDER clima1\n"
        "LISTAR DISPOSITIVOS\n"
        'NOTIFICAR "Programa ejecutado"'
    )

    _valida(texto)


def test_validar_acepta_un_programa_del_parser():
    programa = parse_text("ENCENDER led1")

    assert validar(programa) is None


def test_validar_acepta_una_instruccion_suelta():
    programa = parse_text("ENCENDER led1")

    assert validar(programa.instrucciones[0]) is None


def test_validar_texto_devuelve_none_si_es_valido():
    assert validar_texto("ENCENDER led1") is None


def test_validar_no_modifica_la_tabla_recibida():
    tabla = tabla_inicial()

    validar_texto(
        'CREAR DISPOSITIVO clima2 TIPO CLIMA NOMBRE "Recámara"\n'
        "ELIMINAR DISPOSITIVO led1\n"
        'ACTUALIZAR DISPOSITIVO led2 NOMBRE "Cocina nueva"',
        tabla,
    )

    assert len(tabla) == 5
    assert tabla.obtener("clima2") is None
    assert tabla.obtener("led1").activo is True
    assert tabla.obtener("led2").nombre == "led2"


def test_analizador_no_modifica_la_tabla_recibida():
    tabla = tabla_inicial()
    analizador = AnalizadorSemantico(tabla)
    analizador.validar(parse_text("ELIMINAR DISPOSITIVO led1"))

    assert analizador.tabla.obtener("led1").activo is False
    assert tabla.obtener("led1").activo is True


def test_analizador_cada_validacion_parte_de_la_tabla_base():
    analizador = AnalizadorSemantico()
    analizador.validar(
        parse_text('CREAR DISPOSITIVO clima2 TIPO CLIMA NOMBRE "X"')
    )
    assert analizador.tabla.existe("clima2")

    analizador.validar(parse_text("ENCENDER led1"))
    assert not analizador.tabla.existe("clima2")


def test_programa_vacio_es_valido():
    _valida("")
