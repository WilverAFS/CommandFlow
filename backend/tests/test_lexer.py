"""Pruebas del analizador léxico (issue #1)."""

import pytest

from app.lexer import (
    ESTADOS,
    LEX_INVALID_CHARACTER,
    LEX_UNTERMINATED_STRING,
    PALABRAS_RESERVADAS,
    TIPOS_DISPOSITIVO,
    Lexer,
    LexerError,
    Token,
    TokenType,
    tokenize,
)


def _sin_eof(tokens: list[Token]) -> list[Token]:
    """Devuelve los tokens sin el EOF final."""
    return [token for token in tokens if token.type is not TokenType.EOF]


def _lexemas(tokens: list[Token]) -> list[str]:
    return [token.lexeme for token in _sin_eof(tokens)]


def _tipos(tokens: list[Token]) -> list[TokenType]:
    return [token.type for token in _sin_eof(tokens)]


# ---------------------------------------------------------------------------
# Criterios de aceptación
# ---------------------------------------------------------------------------


def test_encender_led1_produce_palabra_reservada_e_identificador():
    tokens = tokenize("ENCENDER led1")

    assert [(t.type, t.lexeme, t.line, t.column) for t in _sin_eof(tokens)] == [
        (TokenType.PALABRA_RESERVADA, "ENCENDER", 1, 1),
        (TokenType.IDENTIFICADOR, "led1", 1, 10),
    ]
    assert tokens[-1].type is TokenType.EOF
    assert tokens[-1].line == 1
    assert tokens[-1].column == 14


def test_caracter_invalido_reporta_error_y_no_produce_tokens():
    with pytest.raises(LexerError) as excinfo:
        tokenize("ENCENDER led1@")

    error = excinfo.value
    assert error.code == LEX_INVALID_CHARACTER
    assert error.line == 1
    assert error.column == 14
    assert error.error.stage == "LEXICAL"
    assert error.error.message == "Carácter '@' no reconocido"
    assert error.to_dict() == {
        "stage": "LEXICAL",
        "line": 1,
        "column": 14,
        "code": "LEX_INVALID_CHARACTER",
        "message": "Carácter '@' no reconocido",
    }
    # La excepción es la garantía de que no se entrega una lista de tokens.
    assert error.to_list() == [error.to_dict()]


def test_configurar_clima_con_temperatura():
    tokens = tokenize("CONFIGURAR clima1 TEMPERATURA 24")

    assert [(t.type, t.lexeme) for t in _sin_eof(tokens)] == [
        (TokenType.PALABRA_RESERVADA, "CONFIGURAR"),
        (TokenType.IDENTIFICADOR, "clima1"),
        (TokenType.PALABRA_RESERVADA, "TEMPERATURA"),
        (TokenType.ENTERO, "24"),
    ]
    assert [t.column for t in _sin_eof(tokens)] == [1, 12, 19, 31]
    assert tokens[-1].type is TokenType.EOF


def test_gramatica_condicional_con_igualdad_y_estado():
    source = "SI led1 == ENCENDIDO ENTONCES APAGAR led1"
    tokens = tokenize(source)

    assert _lexemas(tokens) == [
        "SI",
        "led1",
        "==",
        "ENCENDIDO",
        "ENTONCES",
        "APAGAR",
        "led1",
    ]
    assert _tipos(tokens) == [
        TokenType.PALABRA_RESERVADA,
        TokenType.IDENTIFICADOR,
        TokenType.IGUALDAD,
        TokenType.PALABRA_RESERVADA,
        TokenType.PALABRA_RESERVADA,
        TokenType.PALABRA_RESERVADA,
        TokenType.IDENTIFICADOR,
    ]

    estado = _sin_eof(tokens)[3]
    assert estado.type is TokenType.PALABRA_RESERVADA
    assert estado.lexeme in ESTADOS
    assert estado.line == 1
    assert estado.column == 12


# ---------------------------------------------------------------------------
# Errores léxicos
# ---------------------------------------------------------------------------


def test_cadena_sin_cerrar_es_error_lexico():
    with pytest.raises(LexerError) as excinfo:
        tokenize('ENVIAR CORREO A "a@b.com')

    error = excinfo.value
    assert error.code == LEX_UNTERMINATED_STRING
    assert error.line == 1
    assert error.column == 17
    assert error.error.message == "Cadena sin comilla de cierre"
    assert error.error.to_dict() == {
        "stage": "LEXICAL",
        "line": 1,
        "column": 17,
        "code": "LEX_UNTERMINATED_STRING",
        "message": "Cadena sin comilla de cierre",
    }


def test_cadena_sin_cerrar_en_otra_linea_reporta_la_linea_correcta():
    with pytest.raises(LexerError) as excinfo:
        tokenize('ENCENDER led1\nNOTIFICAR "hola')

    error = excinfo.value
    assert error.code == LEX_UNTERMINATED_STRING
    assert error.line == 2
    assert error.column == 11


def test_igualdad_incompleta_es_caracter_invalido():
    with pytest.raises(LexerError) as excinfo:
        tokenize("SI led1 = ENCENDIDO ENTONCES APAGAR led1")

    error = excinfo.value
    assert error.code == LEX_INVALID_CHARACTER
    assert error.line == 1
    assert error.column == 9
    assert error.error.message == "Carácter '=' no reconocido"


def test_caracter_invalido_reporta_linea_y_columna_despues_de_salto():
    with pytest.raises(LexerError) as excinfo:
        tokenize("ENCENDER led1\nAPAGAR led2@")

    error = excinfo.value
    assert error.code == LEX_INVALID_CHARACTER
    assert error.line == 2
    assert error.column == 12


def test_reporta_todos_los_caracteres_invalidos():
    with pytest.raises(LexerError) as excinfo:
        tokenize("@ #")

    error = excinfo.value
    assert [(e.code, e.line, e.column) for e in error.errors] == [
        (LEX_INVALID_CHARACTER, 1, 1),
        (LEX_INVALID_CHARACTER, 1, 3),
    ]


def test_acento_fuera_de_cadena_es_caracter_invalido():
    with pytest.raises(LexerError) as excinfo:
        tokenize("ENCENDER ledá")

    assert excinfo.value.code == LEX_INVALID_CHARACTER
    assert excinfo.value.column == 13


def test_lexer_no_devuelve_tokens_parciales_si_hay_error():
    lexer = Lexer("ENCENDER led1@")
    with pytest.raises(LexerError):
        lexer.tokenize()


# ---------------------------------------------------------------------------
# Cadenas, enteros y saltos de línea
# ---------------------------------------------------------------------------


def test_cadena_permite_arroba_y_conserva_comillas():
    source = 'ENVIAR CORREO A "usuario@ejemplo.com" MENSAJE "Hola"'
    tokens = tokenize(source)

    cadenas = [t for t in tokens if t.type is TokenType.CADENA]
    assert [t.lexeme for t in cadenas] == [
        '"usuario@ejemplo.com"',
        '"Hola"',
    ]
    assert [t.column for t in cadenas] == [17, 47]
    assert "usuario@ejemplo.com" not in _lexemas(tokens)


def test_cadena_vacia_es_valida():
    tokens = tokenize('NOTIFICAR ""')
    assert _lexemas(tokens) == ["NOTIFICAR", '""']
    assert _tipos(tokens) == [
        TokenType.PALABRA_RESERVADA,
        TokenType.CADENA,
    ]


def test_salto_de_linea_separa_instrucciones():
    tokens = tokenize("ENCENDER led1\nAPAGAR led2")

    assert _lexemas(tokens) == ["ENCENDER", "led1", "\n", "APAGAR", "led2"]
    salto = _sin_eof(tokens)[2]
    assert salto.type is TokenType.SALTO_LINEA
    assert salto.line == 1
    assert salto.column == 14

    apagar = _sin_eof(tokens)[3]
    assert apagar.line == 2
    assert apagar.column == 1
    assert tokens[-1].line == 2
    assert tokens[-1].column == 12


def test_salto_de_linea_crlf_se_reconoce_una_sola_vez():
    tokens = tokenize("ENCENDER led1\r\nAPAGAR led2")
    saltos = [t for t in tokens if t.type is TokenType.SALTO_LINEA]

    assert len(saltos) == 1
    assert saltos[0].lexeme == "\r\n"
    assert saltos[0].line == 1
    apagar = next(t for t in tokens if t.lexeme == "APAGAR")
    assert (apagar.line, apagar.column) == (2, 1)


def test_enteros_multiples_digitos():
    tokens = tokenize("CONFIGURAR clima1 TEMPERATURA 016")
    entero = next(t for t in tokens if t.type is TokenType.ENTERO)
    assert entero.lexeme == "016"
    assert (entero.line, entero.column) == (1, 31)


# ---------------------------------------------------------------------------
# Palabras reservadas, identificadores y posiciones
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("palabra", sorted(PALABRAS_RESERVADAS))
def test_todas_las_palabras_reservadas_se_reconocen(palabra):
    tokens = tokenize(palabra)
    assert _sin_eof(tokens) == [Token(TokenType.PALABRA_RESERVADA, palabra, 1, 1)]


def test_tipos_de_dispositivo_son_palabras_reservadas():
    for tipo in TIPOS_DISPOSITIVO:
        tokens = tokenize(tipo)
        assert tokens[0].type is TokenType.PALABRA_RESERVADA
        assert tokens[0].lexeme == tipo


def test_todos_los_estados_son_palabras_reservadas():
    assert ESTADOS == {"ENCENDIDO", "APAGADO", "ACTIVADA", "DESACTIVADA"}
    for estado in ESTADOS:
        tokens = tokenize(estado)
        assert tokens[0].type is TokenType.PALABRA_RESERVADA
        assert tokens[0].lexeme == estado


def test_identificador_con_digitos_y_guion_bajo():
    tokens = tokenize("led_2 clima1")
    assert _tipos(tokens) == [
        TokenType.IDENTIFICADOR,
        TokenType.IDENTIFICADOR,
    ]
    assert _lexemas(tokens) == ["led_2", "clima1"]


def test_identificador_no_puede_iniciar_con_guion_bajo():
    # '_x' no es válido: el guion bajo solo aparece después de la primera letra.
    with pytest.raises(LexerError) as excinfo:
        tokenize("_x")
    assert excinfo.value.code == LEX_INVALID_CHARACTER
    assert (excinfo.value.line, excinfo.value.column) == (1, 1)


def test_palabras_reservadas_son_sensibles_a_mayusculas():
    tokens = tokenize("encender led1")
    assert tokens[0].type is TokenType.IDENTIFICADOR
    assert tokens[0].lexeme == "encender"


def test_entrada_vacia_solo_produce_eof():
    tokens = tokenize("")
    assert len(tokens) == 1
    assert tokens[0].type is TokenType.EOF
    assert (tokens[0].line, tokens[0].column) == (1, 1)


def test_espacios_y_tabuladores_no_generan_tokens():
    tokens = tokenize("  ENCENDER\tled1  ")
    assert _lexemas(tokens) == ["ENCENDER", "led1"]
    assert _sin_eof(tokens)[0].column == 3
    assert _sin_eof(tokens)[1].column == 12


def test_to_dict_de_token():
    token = Token(TokenType.IDENTIFICADOR, "led1", 2, 5)
    assert token.to_dict() == {
        "type": "IDENTIFICADOR",
        "lexeme": "led1",
        "line": 2,
        "column": 5,
    }
