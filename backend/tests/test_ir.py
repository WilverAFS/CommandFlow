"""Pruebas del generador de IR y del optimizador (issue #4)."""

import pytest

from app.ir import (
    BARRERAS,
    REGLA_REDUNDANTE,
    REGLA_SOBRESCRITA,
    ResultadoOptimizacion,
    generar_ir,
    generar_ir_texto,
    optimizar,
    optimizar_detallado,
)
from app.lexer import LexerError
from app.parser import ParserError, parse_text
from app.semantico import SemanticError


def _ir(texto: str) -> list[str]:
    return generar_ir(parse_text(texto))


def _opt(texto: str) -> list[str]:
    return generar_ir_texto(texto)


# ---------------------------------------------------------------------------
# Criterios de aceptación
# ---------------------------------------------------------------------------


def test_encender_genera_set_state_on():
    assert _ir("ENCENDER led1") == ["SET_STATE led1 ON", "HALT"]


def test_condicional_genera_get_compare_jump_y_set_state():
    assert _ir(
        "SI led1 == ENCENDIDO ENTONCES APAGAR led1"
    ) == [
        "GET_STATE led1 -> t1",
        "COMPARE t1 == ON -> t2",
        "JUMP_IF_FALSE t2 L1",
        "SET_STATE led1 OFF",
        "L1:",
        "HALT",
    ]


def test_crear_genera_create_device_con_ubicacion():
    assert _ir(
        'CREAR DISPOSITIVO clima2 TIPO CLIMA NOMBRE "Recámara" '
        'UBICACION "Planta alta"'
    ) == [
        'CREATE_DEVICE clima2 CLIMA "Recámara" "Planta alta"',
        "HALT",
    ]


def test_condicional_de_clima_genera_set_property():
    assert _ir(
        "SI clima1 == ENCENDIDO ENTONCES "
        "CONFIGURAR clima1 TEMPERATURA 24"
    ) == [
        "GET_STATE clima1 -> t1",
        "COMPARE t1 == ON -> t2",
        "JUMP_IF_FALSE t2 L1",
        "SET_PROPERTY clima1 TEMPERATURA 24",
        "L1:",
        "HALT",
    ]


def test_encender_dos_veces_se_reduce_a_uno():
    assert _opt("ENCENDER led1\nENCENDER led1") == [
        "SET_STATE led1 ON",
        "HALT",
    ]


def test_encender_y_apagar_queda_en_apagar():
    assert _opt("ENCENDER led1\nAPAGAR led1") == [
        "SET_STATE led1 OFF",
        "HALT",
    ]


def test_temperaturas_sobrescritas_queda_la_ultima():
    assert _opt(
        "CONFIGURAR clima1 TEMPERATURA 20\n"
        "CONFIGURAR clima1 TEMPERATURA 24"
    ) == [
        "SET_PROPERTY clima1 TEMPERATURA 24",
        "HALT",
    ]


# ---------------------------------------------------------------------------
# Traducción completa del AST
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("ENCENDER led1", "SET_STATE led1 ON"),
        ("APAGAR led1", "SET_STATE led1 OFF"),
        ("ACTIVAR alarma1", "SET_STATE alarma1 ON"),
        ("DESACTIVAR alarma1", "SET_STATE alarma1 OFF"),
        ("CONSULTAR led1", "GET_STATE led1"),
        ("LISTAR DISPOSITIVOS", "LIST_DEVICES"),
        ("CONFIGURAR clima1 MODO FRIO", "SET_PROPERTY clima1 MODO FRIO"),
        (
            "CONFIGURAR clima1 TEMPERATURA 22",
            "SET_PROPERTY clima1 TEMPERATURA 22",
        ),
        ("ELIMINAR DISPOSITIVO led1", "DELETE_DEVICE led1"),
    ],
)
def test_traduccion_de_instrucciones_simples(texto, esperado):
    assert _ir(texto) == [esperado, "HALT"]


def test_notificar_genera_notify_entre_comillas():
    assert _ir('NOTIFICAR "Hola mundo"') == [
        'NOTIFY "Hola mundo"',
        "HALT",
    ]


def test_enviar_correo_genera_send_email():
    assert _ir(
        'ENVIAR CORREO A "demo@local.test" MENSAJE "Prueba"'
    ) == [
        'SEND_EMAIL "demo@local.test" "Prueba"',
        "HALT",
    ]


def test_actualizar_genera_update_device():
    assert _ir(
        'ACTUALIZAR DISPOSITIVO led1 NOMBRE "Sala principal"'
    ) == [
        'UPDATE_DEVICE led1 NOMBRE "Sala principal"',
        "HALT",
    ]


def test_crear_sin_ubicacion_omite_el_ultimo_operando():
    assert _ir(
        'CREAR DISPOSITIVO clima2 TIPO CLIMA NOMBRE "Recámara"'
    ) == [
        'CREATE_DEVICE clima2 CLIMA "Recámara"',
        "HALT",
    ]


def test_condicional_con_alarma_mapea_activada_a_on():
    assert _ir(
        "SI alarma1 == ACTIVADA ENTONCES DESACTIVAR alarma1"
    ) == [
        "GET_STATE alarma1 -> t1",
        "COMPARE t1 == ON -> t2",
        "JUMP_IF_FALSE t2 L1",
        "SET_STATE alarma1 OFF",
        "L1:",
        "HALT",
    ]


def test_condicional_con_alarma_mapea_desactivada_a_off():
    ir = _ir(
        "SI alarma1 == DESACTIVADA ENTONCES ACTIVAR alarma1"
    )

    assert ir[1] == "COMPARE t1 == OFF -> t2"


def test_varios_condicionales_no_repiten_temporales_ni_etiquetas():
    ir = _ir(
        "SI led1 == ENCENDIDO ENTONCES APAGAR led1\n"
        "SI led2 == ENCENDIDO ENTONCES APAGAR led2"
    )

    assert ir == [
        "GET_STATE led1 -> t1",
        "COMPARE t1 == ON -> t2",
        "JUMP_IF_FALSE t2 L1",
        "SET_STATE led1 OFF",
        "L1:",
        "GET_STATE led2 -> t3",
        "COMPARE t3 == ON -> t4",
        "JUMP_IF_FALSE t4 L2",
        "SET_STATE led2 OFF",
        "L2:",
        "HALT",
    ]


def test_programa_completo_termina_en_halt():
    ir = _ir(
        'CREAR DISPOSITIVO clima2 TIPO CLIMA NOMBRE "Recámara"\n'
        "ENCENDER clima2\n"
        "CONSULTAR led1\n"
        'NOTIFICAR "Fin"'
    )

    assert ir[-1] == "HALT"
    assert ir.count("HALT") == 1


def test_programa_vacio_solo_genera_halt():
    assert _ir("") == ["HALT"]


def test_todas_las_instrucciones_de_la_ir_estan_cubiertas():
    ir = _ir(
        "ENCENDER led1\n"
        "CONSULTAR led2\n"
        "SI led1 == ENCENDIDO ENTONCES APAGAR led1\n"
        'CREAR DISPOSITIVO clima2 TIPO CLIMA NOMBRE "Recámara"\n'
        'ACTUALIZAR DISPOSITIVO clima2 UBICACION "Sala"\n'
        "ELIMINAR DISPOSITIVO led2\n"
        "CONFIGURAR clima1 TEMPERATURA 22\n"
        "LISTAR DISPOSITIVOS\n"
        'NOTIFICAR "Hola"\n'
        'ENVIAR CORREO A "a@b.com" MENSAJE "Hola"'
    )

    operaciones = {instruccion.split()[0] for instruccion in ir}
    operaciones.discard("L1:")
    assert operaciones == {
        "CREATE_DEVICE",
        "DELETE_DEVICE",
        "GET_STATE",
        "SET_STATE",
        "COMPARE",
        "JUMP_IF_FALSE",
        "SET_PROPERTY",
        "UPDATE_DEVICE",
        "LIST_DEVICES",
        "NOTIFY",
        "SEND_EMAIL",
        "HALT",
    }


# ---------------------------------------------------------------------------
# El generador asume un AST ya validado
# ---------------------------------------------------------------------------


def test_generar_ir_no_revalida_la_semantica():
    # ENCENDER alarma1 es inválido semánticamente, pero el generador de IR
    # asume que el AST ya pasó por el analizador semántico.
    assert _ir("ENCENDER alarma1") == ["SET_STATE alarma1 ON", "HALT"]


def test_pipeline_completo_si_valida_la_semantica():
    with pytest.raises(SemanticError):
        generar_ir_texto("ENCENDER alarma1")


@pytest.mark.parametrize(
    "texto",
    [
        "ENCENDER led1@",
        "ENCENDER",
        "ENCENDER dispositivo99",
    ],
)
def test_errores_de_cada_fase_se_propagan(texto):
    with pytest.raises((LexerError, ParserError, SemanticError)):
        generar_ir_texto(texto)


def test_error_lexico_no_genera_ir():
    with pytest.raises(LexerError):
        generar_ir_texto("ENCENDER led1@")


def test_error_sintactico_no_genera_ir():
    with pytest.raises(ParserError):
        generar_ir_texto("ENCENDER")


def test_error_semantico_no_genera_ir():
    with pytest.raises(SemanticError):
        generar_ir_texto("ENCENDER dispositivo99")


# ---------------------------------------------------------------------------
# Optimización 1: instrucciones redundantes
# ---------------------------------------------------------------------------


def test_set_state_duplicado_se_reduce():
    assert optimizar(
        ["SET_STATE led1 ON", "SET_STATE led1 ON", "HALT"]
    ) == ["SET_STATE led1 ON", "HALT"]


def test_set_property_duplicado_se_reduce():
    assert optimizar(
        [
            "SET_PROPERTY clima1 TEMPERATURA 24",
            "SET_PROPERTY clima1 TEMPERATURA 24",
            "HALT",
        ]
    ) == ["SET_PROPERTY clima1 TEMPERATURA 24", "HALT"]


def test_set_state_duplicado_no_adyacente_tambien_se_reduce():
    assert optimizar(
        [
            "SET_STATE led1 ON",
            "SET_STATE led2 ON",
            "SET_STATE led1 ON",
            "HALT",
        ]
    ) == ["SET_STATE led2 ON", "SET_STATE led1 ON", "HALT"]


# ---------------------------------------------------------------------------
# Optimización 2: asignaciones sobrescritas
# ---------------------------------------------------------------------------


def test_set_state_sobrescrito_queda_en_el_ultimo():
    assert optimizar(
        ["SET_STATE led1 ON", "SET_STATE led1 OFF", "HALT"]
    ) == ["SET_STATE led1 OFF", "HALT"]


def test_set_property_sobrescrito_queda_en_el_ultimo():
    assert optimizar(
        [
            "SET_PROPERTY clima1 TEMPERATURA 20",
            "SET_PROPERTY clima1 TEMPERATURA 24",
            "HALT",
        ]
    ) == ["SET_PROPERTY clima1 TEMPERATURA 24", "HALT"]


def test_cadena_de_escrituras_queda_en_la_ultima():
    assert optimizar(
        [
            "SET_STATE led1 ON",
            "SET_STATE led1 OFF",
            "SET_STATE led1 ON",
            "HALT",
        ]
    ) == ["SET_STATE led1 ON", "HALT"]


def test_escrituras_a_otros_dispositivos_no_bloquean():
    assert optimizar(
        [
            "SET_STATE led1 ON",
            "SET_STATE led2 ON",
            "SET_STATE led1 OFF",
            "HALT",
        ]
    ) == ["SET_STATE led2 ON", "SET_STATE led1 OFF", "HALT"]


def test_otra_propiedad_del_mismo_clima_no_bloquea():
    assert optimizar(
        [
            "SET_PROPERTY clima1 TEMPERATURA 20",
            "SET_PROPERTY clima1 MODO FRIO",
            "SET_PROPERTY clima1 TEMPERATURA 24",
            "HALT",
        ]
    ) == [
        "SET_PROPERTY clima1 MODO FRIO",
        "SET_PROPERTY clima1 TEMPERATURA 24",
        "HALT",
    ]


def test_set_state_y_set_property_son_objetivos_distintos():
    assert optimizar(
        [
            "SET_STATE clima1 ON",
            "SET_PROPERTY clima1 TEMPERATURA 24",
            "SET_STATE clima1 OFF",
            "HALT",
        ]
    ) == [
        "SET_PROPERTY clima1 TEMPERATURA 24",
        "SET_STATE clima1 OFF",
        "HALT",
    ]


# ---------------------------------------------------------------------------
# Barreras y lecturas
# ---------------------------------------------------------------------------


def test_lectura_del_mismo_dispositivo_impide_optimizar():
    ir = [
        "SET_STATE led1 ON",
        "GET_STATE led1",
        "SET_STATE led1 OFF",
        "HALT",
    ]

    assert optimizar(ir) == ir


def test_lectura_de_otro_dispositivo_no_impide_optimizar():
    assert optimizar(
        [
            "SET_STATE led1 ON",
            "GET_STATE led2",
            "SET_STATE led1 OFF",
            "HALT",
        ]
    ) == ["GET_STATE led2", "SET_STATE led1 OFF", "HALT"]


@pytest.mark.parametrize(
    "bloqueante",
    [
        "COMPARE t1 == ON -> t2",
        "JUMP_IF_FALSE t2 L1",
        "LIST_DEVICES",
        "L1:",
    ],
)
def test_lecturas_y_saltos_impiden_optimizar(bloqueante):
    ir = [
        "SET_STATE led1 ON",
        bloqueante,
        "SET_STATE led1 OFF",
        "HALT",
    ]

    assert optimizar(ir) == ir


@pytest.mark.parametrize(
    "barrera",
    [
        'SEND_EMAIL "a@b.com" "Hola"',
        'NOTIFY "Hola"',
        'CREATE_DEVICE clima2 CLIMA "Recámara"',
        "DELETE_DEVICE led1",
    ],
)
def test_barreras_impiden_optimizar(barrera):
    ir = [
        "SET_STATE led1 ON",
        barrera,
        "SET_STATE led1 OFF",
        "HALT",
    ]

    assert optimizar(ir) == ir


def test_barreras_nunca_se_eliminan_ni_cambian_de_orden():
    ir = [
        'NOTIFY "inicio"',
        "SET_STATE led1 ON",
        'SEND_EMAIL "a@b.com" "Hola"',
        "SET_STATE led1 OFF",
        'CREATE_DEVICE clima2 CLIMA "Recámara"',
        "SET_STATE led2 ON",
        "DELETE_DEVICE led2",
        'NOTIFY "fin"',
        "HALT",
    ]

    optimizada = optimizar(ir)

    barreras_originales = [
        instruccion for instruccion in ir if instruccion.split()[0] in BARRERAS
    ]
    barreras_optimizadas = [
        instruccion
        for instruccion in optimizada
        if instruccion.split()[0] in BARRERAS
    ]
    assert barreras_optimizadas == barreras_originales


def test_update_device_del_mismo_dispositivo_impide_optimizar():
    ir = [
        "SET_STATE led1 ON",
        'UPDATE_DEVICE led1 NOMBRE "Sala"',
        "SET_STATE led1 OFF",
        "HALT",
    ]

    assert optimizar(ir) == ir


def test_update_device_de_otro_dispositivo_no_impide_optimizar():
    assert optimizar(
        [
            "SET_STATE led1 ON",
            'UPDATE_DEVICE led2 NOMBRE "Cocina"',
            "SET_STATE led1 OFF",
            "HALT",
        ]
    ) == [
        'UPDATE_DEVICE led2 NOMBRE "Cocina"',
        "SET_STATE led1 OFF",
        "HALT",
    ]


def test_halt_nunca_se_elimina():
    assert optimizar(
        ["SET_STATE led1 ON", "HALT"]
    ) == ["SET_STATE led1 ON", "HALT"]


def test_etiqueta_nunca_se_elimina_ni_mueve():
    ir = [
        "SET_STATE led1 ON",
        "L1:",
        "SET_STATE led1 OFF",
        "HALT",
    ]

    assert optimizar(ir) == ir


def test_optimizar_es_idempotente():
    ir = [
        "SET_STATE led1 ON",
        "SET_STATE led1 OFF",
        "SET_STATE led2 ON",
        "HALT",
    ]

    una_vez = optimizar(ir)
    assert optimizar(una_vez) == una_vez


def test_optimizar_acepta_tupla():
    assert optimizar(
        ("SET_STATE led1 ON", "SET_STATE led1 OFF", "HALT")
    ) == ["SET_STATE led1 OFF", "HALT"]


# ---------------------------------------------------------------------------
# Registro de transformaciones
# ---------------------------------------------------------------------------


def test_optimizar_detallado_registra_redundantes_y_sobrescritas():
    resultado = optimizar_detallado(
        [
            "SET_STATE led1 ON",
            "SET_STATE led1 ON",
            "SET_STATE led1 OFF",
            "HALT",
        ]
    )

    assert isinstance(resultado, ResultadoOptimizacion)
    assert resultado.ir_original == (
        "SET_STATE led1 ON",
        "SET_STATE led1 ON",
        "SET_STATE led1 OFF",
        "HALT",
    )
    assert resultado.ir_optimizada == ("SET_STATE led1 OFF", "HALT")
    assert [t.regla for t in resultado.transformaciones] == [
        REGLA_REDUNDANTE,
        REGLA_SOBRESCRITA,
    ]
    assert resultado.transformaciones[0].instruccion == "SET_STATE led1 ON"
    assert (
        resultado.transformaciones[0].reemplazada_por
        == "SET_STATE led1 ON"
    )


def test_optimizar_detallado_sin_cambios_no_registra_transformaciones():
    ir = ["GET_STATE led1", "HALT"]
    resultado = optimizar_detallado(ir)

    assert resultado.ir_optimizada == tuple(ir)
    assert resultado.transformaciones == ()


# ---------------------------------------------------------------------------
# La optimización conserva el comportamiento
# ---------------------------------------------------------------------------


def _simular(
    ir: list[str], estados_iniciales: dict[str, str] | None = None
) -> tuple[dict[str, str], dict[tuple[str, str], str], list, list]:
    """Intérprete mínimo de la IR para comparar original y optimizada.

    Solo modela lo necesario para comprobar que las optimizaciones conservan
    el estado final, las lecturas y los efectos externos.  No sustituye al
    ejecutor del issue #7.
    """
    estados = dict(estados_iniciales or {})
    propiedades: dict[tuple[str, str], str] = {}
    temporales: dict[str, object] = {}
    lecturas: list[tuple[str, str | None]] = []
    efectos: list[str] = []
    etiquetas = {
        instruccion.strip()[:-1]: indice
        for indice, instruccion in enumerate(ir)
        if instruccion.strip().endswith(":")
        and " " not in instruccion.strip()
    }

    pc = 0
    while pc < len(ir):
        instruccion = ir[pc]
        if instruccion.strip().endswith(":") and " " not in instruccion.strip():
            pc += 1
            continue

        partes = instruccion.split()
        operacion = partes[0]

        if operacion == "HALT":
            break
        if operacion == "SET_STATE":
            estados[partes[1]] = partes[2]
        elif operacion == "SET_PROPERTY":
            propiedades[(partes[1], partes[2])] = partes[3]
        elif operacion == "GET_STATE":
            lecturas.append((partes[1], estados.get(partes[1])))
            if len(partes) >= 4 and partes[2] == "->":
                temporales[partes[3]] = estados.get(partes[1])
        elif operacion == "COMPARE":
            izquierda = temporales.get(partes[1], partes[1])
            derecha = temporales.get(partes[3], partes[3])
            if partes[2] == "==":
                temporales[partes[5]] = izquierda == derecha
            else:
                raise AssertionError(f"Operador no soportado: {partes[2]}")
        elif operacion == "JUMP_IF_FALSE":
            if not temporales.get(partes[1], False):
                pc = etiquetas[partes[2]]
                continue
        elif operacion in {
            "LIST_DEVICES",
            "NOTIFY",
            "SEND_EMAIL",
            "CREATE_DEVICE",
            "UPDATE_DEVICE",
            "DELETE_DEVICE",
        }:
            efectos.append(instruccion)
        else:
            raise AssertionError(f"Instrucción no soportada: {instruccion}")
        pc += 1

    return estados, propiedades, lecturas, efectos


@pytest.mark.parametrize(
    ("texto", "estados"),
    [
        (
            "ENCENDER led1\nAPAGAR led1",
            {"led1": "OFF"},
        ),
        (
            "ENCENDER led1\nENCENDER led1",
            {"led1": "OFF"},
        ),
        (
            "ENCENDER led1\nENCENDER led2\nAPAGAR led1\nAPAGAR led2",
            {"led1": "OFF", "led2": "OFF"},
        ),
        (
            "CONFIGURAR clima1 TEMPERATURA 20\n"
            "CONFIGURAR clima1 TEMPERATURA 24",
            {},
        ),
        (
            "SI led1 == ENCENDIDO ENTONCES APAGAR led1",
            {"led1": "ON"},
        ),
        (
            "SI led1 == ENCENDIDO ENTONCES APAGAR led1\n"
            "SI led2 == APAGADO ENTONCES ENCENDER led2",
            {"led1": "ON", "led2": "OFF"},
        ),
        (
            'ENCENDER led1\nNOTIFICAR "aviso"\nAPAGAR led1',
            {"led1": "OFF"},
        ),
        (
            "ENCENDER led1\nCONSULTAR led1\nAPAGAR led1",
            {"led1": "OFF"},
        ),
        (
            "ENCENDER led1\n"
            'ENVIAR CORREO A "a@b.com" MENSAJE "Hola"\n'
            "APAGAR led1",
            {"led1": "OFF"},
        ),
    ],
)
def test_la_optimizacion_conserva_el_comportamiento(texto, estados):
    original = _ir(texto)
    optimizada = optimizar(original)

    assert _simular(optimizada, estados) == _simular(original, estados)


def test_la_optimizacion_realmente_elimina_instrucciones_en_el_ejemplo():
    original = _ir("ENCENDER led1\nAPAGAR led1")

    assert len(optimizar(original)) < len(original)
