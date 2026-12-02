"""Analizador léxico: convierte el texto en tokens.

Reconoce palabras reservadas, identificadores, operadores, estados y
cadenas. Reporta errores léxicos, por ejemplo un carácter no reconocido
como '@' en `ENCENDER led1@`.

La implementación vive en :mod:`app.lexer.lexer`; este paquete expone la API
pública que consumirá el parser::

    from app.lexer import tokenize

    tokens = tokenize("ENCENDER led1")
"""

from app.lexer.lexer import (
    ESTADOS,
    LEX_INVALID_CHARACTER,
    LEX_UNTERMINATED_STRING,
    PALABRAS_CLAVE,
    PALABRAS_RESERVADAS,
    TIPOS_DISPOSITIVO,
    Lexer,
    LexerError,
    LexicalError,
    Token,
    TokenType,
    tokenize,
)

__all__ = [
    "ESTADOS",
    "LEX_INVALID_CHARACTER",
    "LEX_UNTERMINATED_STRING",
    "PALABRAS_CLAVE",
    "PALABRAS_RESERVADAS",
    "TIPOS_DISPOSITIVO",
    "Lexer",
    "LexerError",
    "LexicalError",
    "Token",
    "TokenType",
    "tokenize",
]
