"""Analizador sintáctico y AST.

Verifica que la secuencia de tokens corresponda con alguna producción de
la gramática (docs/gramatica.md) y construye el árbol sintáctico abstracto.
Reporta errores sintácticos, por ejemplo `ENCENDER` sin identificador.

API pública::

    from app.parser import parse, parse_text

    ast = parse_text("ENCENDER led1")
    ast = parse(tokenize("ENCENDER led1"))

``parse`` recibe tokens y ``parse_text`` recibe el texto completo (ejecuta el
lexer primero).  Los errores léxicos se propagan sin ejecutar el parser.
"""

from app.parser.ast import (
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
    Instruccion,
    Listar,
    Nodo,
    Notificar,
    Programa,
    UpdateDevice,
)
from app.parser.parser import (
    MODOS_CLIMA,
    Parser,
    ParserError,
    SIN_INCOMPLETE_INSTRUCTION,
    SIN_UNEXPECTED_TOKEN,
    STAGE_SYNTACTIC,
    parse,
    parse_text,
)

__all__ = [
    "Activar",
    "Apagar",
    "ComparacionEstado",
    "Condicional",
    "ConfigureClimate",
    "Consultar",
    "CreateDevice",
    "DeleteDevice",
    "Desactivar",
    "Encender",
    "EnviarCorreo",
    "Instruccion",
    "Listar",
    "MODOS_CLIMA",
    "Nodo",
    "Notificar",
    "Parser",
    "ParserError",
    "Programa",
    "SIN_INCOMPLETE_INSTRUCTION",
    "SIN_UNEXPECTED_TOKEN",
    "STAGE_SYNTACTIC",
    "UpdateDevice",
    "parse",
    "parse_text",
]
