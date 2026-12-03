"""Pruebas del analizador sintáctico y del AST (issue #2)."""

from dataclasses import FrozenInstanceError

import pytest

from app.lexer import LexerError, tokenize
from app.parser import (
    Activar,
    Apagar,
    ComparacionEstado,
    Condicional,
    ConfigureClimate,
    Consultar,
    CreateDevice,
    DeleteDevice,
    Desactivar,
    Encender,
    EnviarCorreo,
    Listar,
    Notificar,
    Parser,
    ParserError,
    Programa,
    SIN_INCOMPLETE_INSTRUCTION,
    SIN_UNEXPECTED_TOKEN,
    UpdateDevice,
    parse,
    parse_text,
)


def _programa(texto: str) -> Programa:
    ast = parse_text(texto)
    assert isinstance(ast, Programa)
    return ast


def _una(texto: str):
    ast = _programa(texto)
    assert len(ast.instrucciones) == 1
    return ast.instrucciones[0]


# ---------------------------------------------------------------------------
# Criterios de aceptación
# ---------------------------------------------------------------------------


def test_encender_produce_nodo_encender():
    nodo = _una("ENCENDER led1")

    assert isinstance(nodo, Encender)
    assert nodo.identificador == "led1"
    assert nodo.device_id == "led1"
    assert (nodo.line, nodo.column) == (1, 1)


def test_condicional_produce_condicion_e_instruccion():
    nodo = _una("SI led1 == ENCENDIDO ENTONCES APAGAR led1")

    assert isinstance(nodo, Condicional)
    assert isinstance(nodo.condicion, ComparacionEstado)
    assert nodo.condicion.identificador == "led1"
    assert nodo.condicion.operador == "=="
    assert nodo.condicion.estado == "ENCENDIDO"
    assert isinstance(nodo.instruccion, Apagar)
    assert nodo.instruccion.identificador == "led1"

    # Aliases de la documentación del AST.
    assert nodo.condition is nodo.condicion
    assert nodo.then_instruction is nodo.instruccion
    assert nodo.identificador == "led1"
    assert nodo.estado == "ENCENDIDO"
    assert (nodo.line, nodo.column) == (1, 1)


def test_crear_dispositivo_produce_create_device():
    nodo = _una(
        'CREAR DISPOSITIVO clima2 TIPO CLIMA NOMBRE "Recámara"'
    )

    assert isinstance(nodo, CreateDevice)
    assert nodo.identificador == "clima2"
    assert nodo.tipo == "CLIMA"
    assert nodo.nombre == "Recámara"
    assert nodo.ubicacion is None
    assert (nodo.id, nodo.type, nodo.name, nodo.location) == (
        "clima2",
        "CLIMA",
        "Recámara",
        None,
    )
    assert (nodo.line, nodo.column) == (1, 1)


def test_configurar_clima_temperatura_produce_configure_climate():
    nodo = _una("CONFIGURAR clima1 TEMPERATURA 24")

    assert isinstance(nodo, ConfigureClimate)
    assert nodo.identificador == "clima1"
    assert nodo.propiedad == "TEMPERATURA"
    assert nodo.valor == 24
    assert isinstance(nodo.valor, int)
    assert (nodo.id, nodo.property, nodo.value) == (
        "clima1",
        "TEMPERATURA",
        24,
    )


def test_encender_sin_identificador_reporta_error_sintactico():
    with pytest.raises(ParserError) as excinfo:
        parse_text("ENCENDER")

    error = excinfo.value
    assert error.code == SIN_INCOMPLETE_INSTRUCTION
    assert error.stage == "SYNTACTIC"
    assert error.line == 1
    assert error.column == 9
    assert "identificador de dispositivo" in error.message
    assert error.to_dict() == {
        "stage": "SYNTACTIC",
        "line": 1,
        "column": 9,
        "code": SIN_INCOMPLETE_INSTRUCTION,
        "message": error.message,
    }


# ---------------------------------------------------------------------------
# Controles y consultas simples
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("texto", "clase"),
    [
        ("APAGAR led1", Apagar),
        ("ACTIVAR alarma1", Activar),
        ("DESACTIVAR alarma1", Desactivar),
        ("CONSULTAR led2", Consultar),
    ],
)
def test_controles_simples(texto, clase):
    nodo = _una(texto)
    assert isinstance(nodo, clase)
    assert nodo.identificador == texto.split()[1]


def test_listar_dispositivos():
    nodo = _una("LISTAR DISPOSITIVOS")
    assert isinstance(nodo, Listar)


# ---------------------------------------------------------------------------
# CRUD de dispositivos
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "tipo", ["LED", "ALARMA", "VENTILADOR", "CLIMA"]
)
def test_crear_dispositivo_con_todos_los_tipos(tipo):
    nodo = _una(
        f'CREAR DISPOSITIVO nuevo1 TIPO {tipo} NOMBRE "Nuevo"'
    )
    assert isinstance(nodo, CreateDevice)
    assert nodo.tipo == tipo


def test_crear_dispositivo_con_ubicacion_opcional():
    nodo = _una(
        'CREAR DISPOSITIVO clima2 TIPO CLIMA NOMBRE "Recámara" '
        'UBICACION "Planta alta"'
    )
    assert isinstance(nodo, CreateDevice)
    assert nodo.ubicacion == "Planta alta"
    assert nodo.location == "Planta alta"


def test_actualizar_dispositivo_nombre():
    nodo = _una(
        'ACTUALIZAR DISPOSITIVO clima2 NOMBRE "Clima recámara"'
    )
    assert isinstance(nodo, UpdateDevice)
    assert nodo.identificador == "clima2"
    assert nodo.campo == "NOMBRE"
    assert nodo.valor == "Clima recámara"
    assert (nodo.id, nodo.field, nodo.value) == (
        "clima2",
        "NOMBRE",
        "Clima recámara",
    )


def test_actualizar_dispositivo_ubicacion():
    nodo = _una(
        'ACTUALIZAR DISPOSITIVO clima2 UBICACION "Planta alta"'
    )
    assert isinstance(nodo, UpdateDevice)
    assert nodo.campo == "UBICACION"
    assert nodo.valor == "Planta alta"


def test_eliminar_dispositivo():
    nodo = _una("ELIMINAR DISPOSITIVO clima2")
    assert isinstance(nodo, DeleteDevice)
    assert nodo.identificador == "clima2"
    assert nodo.id == "clima2"


# ---------------------------------------------------------------------------
# Clima, notificaciones y correo
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("modo", ["FRIO", "VENTILACION", "AUTOMATICO"])
def test_configurar_clima_modo(modo):
    nodo = _una(f"CONFIGURAR clima1 MODO {modo}")
    assert isinstance(nodo, ConfigureClimate)
    assert nodo.propiedad == "MODO"
    assert nodo.valor == modo


def test_notificar_cadena():
    nodo = _una('NOTIFICAR "Temperatura ajustada"')
    assert isinstance(nodo, Notificar)
    assert nodo.mensaje == "Temperatura ajustada"


def test_notificar_cadena_con_arroba():
    nodo = _una('NOTIFICAR "Hola @ usuario"')
    assert isinstance(nodo, Notificar)
    assert nodo.mensaje == "Hola @ usuario"


def test_enviar_correo():
    nodo = _una('ENVIAR CORREO A "demo@local.test" MENSAJE "Prueba"')
    assert isinstance(nodo, EnviarCorreo)
    assert nodo.destinatario == "demo@local.test"
    assert nodo.mensaje == "Prueba"
    assert nodo.recipient == "demo@local.test"


# ---------------------------------------------------------------------------
# Programas de varias instrucciones y líneas vacías
# ---------------------------------------------------------------------------


def test_programa_con_varias_instrucciones_y_lineas_vacias():
    texto = (
        "\n\n"
        "ENCENDER led1\n"
        "\n"
        "APAGAR led2\n"
        "CONSULTAR led1\n"
        "\n"
    )
    ast = _programa(texto)

    assert [type(nodo) for nodo in ast.instrucciones] == [
        Encender,
        Apagar,
        Consultar,
    ]
    assert [nodo.line for nodo in ast.instrucciones] == [3, 5, 6]
    assert [nodo.column for nodo in ast.instrucciones] == [1, 1, 1]


def test_programa_vacio_es_valido():
    ast = _programa("")
    assert ast.instrucciones == ()


def test_programa_solo_con_lineas_vacias_es_valido():
    ast = _programa("\n \n\t\n")
    assert ast.instrucciones == ()


def test_condicional_con_instruccion_simple_en_la_accion():
    nodo = _una(
        "SI clima1 == ENCENDIDO ENTONCES CONFIGURAR clima1 TEMPERATURA 22"
    )
    assert isinstance(nodo, Condicional)
    assert isinstance(nodo.instruccion, ConfigureClimate)
    assert nodo.instruccion.valor == 22


def test_parse_recibe_tokens_del_lexer():
    ast = parse(tokenize('NOTIFICAR "Hola"'))
    assert len(ast.instrucciones) == 1
    assert isinstance(ast.instrucciones[0], Notificar)


def test_parser_puede_reutilizarse():
    parser = Parser(tokenize("ENCENDER led1"))
    assert len(parser.parse().instrucciones) == 1
    assert len(parser.parse().instrucciones) == 1


# ---------------------------------------------------------------------------
# Errores sintácticos
# ---------------------------------------------------------------------------


def test_token_inesperado_despues_de_instruccion():
    with pytest.raises(ParserError) as excinfo:
        parse_text("ENCENDER led1 led2")

    error = excinfo.value
    assert error.code == SIN_UNEXPECTED_TOKEN
    assert error.stage == "SYNTACTIC"
    assert (error.line, error.column) == (1, 15)
    assert "led2" in error.message


def test_identificador_invalido_por_palabra_reservada():
    with pytest.raises(ParserError) as excinfo:
        parse_text("ENCENDER APAGAR")

    assert excinfo.value.code == SIN_UNEXPECTED_TOKEN
    assert excinfo.value.column == 10


def test_instruccion_incompleta_al_final_de_linea():
    with pytest.raises(ParserError) as excinfo:
        parse_text("ENCENDER\nAPAGAR led1")

    error = excinfo.value
    assert error.code == SIN_INCOMPLETE_INSTRUCTION
    assert (error.line, error.column) == (1, 9)


def test_condicional_anidado_es_error_de_sintaxis():
    texto = (
        "SI led1 == ENCENDIDO ENTONCES "
        "SI led1 == APAGADO ENTONCES APAGAR led1"
    )
    with pytest.raises(ParserError) as excinfo:
        parse_text(texto)

    error = excinfo.value
    assert error.code == SIN_UNEXPECTED_TOKEN
    assert (error.line, error.column) == (1, 31)
    assert "anidarse" in error.message


def test_condicional_sin_accion_es_incompleto():
    with pytest.raises(ParserError) as excinfo:
        parse_text("SI led1 == ENCENDIDO ENTONCES")

    assert excinfo.value.code == SIN_INCOMPLETE_INSTRUCTION


def test_condicional_exige_operador_igualdad():
    with pytest.raises(ParserError) as excinfo:
        parse_text("SI led1 ENCENDIDO ENTONCES APAGAR led1")

    error = excinfo.value
    assert error.code == SIN_UNEXPECTED_TOKEN
    assert (error.line, error.column) == (1, 9)
    assert "==" in error.message


def test_condicional_exige_estado_valido():
    with pytest.raises(ParserError) as excinfo:
        parse_text("SI led1 == ENCENDIDO2 ENTONCES APAGAR led1")

    assert excinfo.value.code == SIN_UNEXPECTED_TOKEN
    assert "estado" in excinfo.value.message


def test_listar_exige_dispositivos():
    with pytest.raises(ParserError) as excinfo:
        parse_text("LISTAR led1")

    assert excinfo.value.code == SIN_UNEXPECTED_TOKEN
    assert "DISPOSITIVOS" in excinfo.value.message


def test_listar_no_admite_tokens_extra():
    with pytest.raises(ParserError) as excinfo:
        parse_text("LISTAR DISPOSITIVOS led1")

    assert excinfo.value.code == SIN_UNEXPECTED_TOKEN
    assert excinfo.value.column == 21


def test_crear_exige_tipo_valido():
    with pytest.raises(ParserError) as excinfo:
        parse_text(
            'CREAR DISPOSITIVO clima2 TIPO FOCO NOMBRE "Recámara"'
        )

    assert excinfo.value.code == SIN_UNEXPECTED_TOKEN
    assert "tipo de dispositivo" in excinfo.value.message


def test_crear_exige_nombre_cadena():
    with pytest.raises(ParserError) as excinfo:
        parse_text("CREAR DISPOSITIVO clima2 TIPO CLIMA NOMBRE")

    assert excinfo.value.code == SIN_INCOMPLETE_INSTRUCTION


def test_actualizar_exige_campo_permitido():
    with pytest.raises(ParserError) as excinfo:
        parse_text(
            'ACTUALIZAR DISPOSITIVO clima2 ESTADO "ENCENDIDO"'
        )

    assert excinfo.value.code == SIN_UNEXPECTED_TOKEN
    assert "NOMBRE o UBICACION" in excinfo.value.message


def test_configurar_exige_propiedad_valida():
    with pytest.raises(ParserError) as excinfo:
        parse_text("CONFIGURAR clima1 VELOCIDAD 2")

    assert excinfo.value.code == SIN_UNEXPECTED_TOKEN
    assert "TEMPERATURA o MODO" in excinfo.value.message


def test_configurar_temperatura_exige_entero():
    with pytest.raises(ParserError) as excinfo:
        parse_text("CONFIGURAR clima1 TEMPERATURA")

    assert excinfo.value.code == SIN_INCOMPLETE_INSTRUCTION


def test_configurar_temperatura_rechaza_cadena():
    with pytest.raises(ParserError) as excinfo:
        parse_text('CONFIGURAR clima1 TEMPERATURA "24"')

    assert excinfo.value.code == SIN_UNEXPECTED_TOKEN
    assert "número entero" in excinfo.value.message


def test_configurar_modo_invalido():
    with pytest.raises(ParserError) as excinfo:
        parse_text("CONFIGURAR clima1 MODO CALOR")

    assert excinfo.value.code == SIN_UNEXPECTED_TOKEN
    assert "modo de clima" in excinfo.value.message


def test_instruccion_desconocida():
    with pytest.raises(ParserError) as excinfo:
        parse_text("FRIO")

    assert excinfo.value.code == SIN_UNEXPECTED_TOKEN


def test_error_lexico_no_ejecuta_el_parser(monkeypatch):
    def parse_no_debe_ejecutarse(self):
        raise AssertionError("El parser no debe ejecutarse con error léxico")

    monkeypatch.setattr(Parser, "parse", parse_no_debe_ejecutarse)

    with pytest.raises(LexerError):
        parse_text("ENCENDER led1@")


# ---------------------------------------------------------------------------
# AST inmutable y serializable
# ---------------------------------------------------------------------------


def test_nodos_son_inmutables():
    nodo = _una("ENCENDER led1")
    with pytest.raises(FrozenInstanceError):
        nodo.identificador = "led2"


def test_ast_se_serializa_a_diccionario():
    ast = _programa("ENCENDER led1")
    data = ast.to_dict()

    assert data["type"] == "Programa"
    assert data["instrucciones"][0] == {
        "type": "Encender",
        "identificador": "led1",
        "line": 1,
        "column": 1,
    }
