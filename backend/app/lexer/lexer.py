"""Implementación del analizador léxico de CommandFlow.

El lexer recorre el texto de la consola y produce una lista de :class:`Token`
con tipo, lexema, línea y columna.  Si encuentra algún error léxico no
devuelve tokens: lanza :class:`LexerError` con los errores detectados.  De
esta forma el parser (issue #2) nunca se ejecuta sobre una entrada inválida.

La gramática de referencia está en ``docs/gramatica.md`` y en la sección
"Gramática formal" de ``Documentacion-CommandFlow``.

Ejemplo de uso::

    from app.lexer import tokenize

    tokens = tokenize("ENCENDER led1")
    for token in tokens:
        print(token.type, token.lexeme, token.line, token.column)

Los tokens de fin de entrada se representan con :attr:`TokenType.EOF`.
Las palabras reservadas, los tipos de dispositivo y los estados comparten el
tipo :attr:`TokenType.PALABRA_RESERVADA`; el lexema permite distinguirlos.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class TokenType(StrEnum):
    """Tipos de token definidos en la tabla de tokens del lenguaje."""

    PALABRA_RESERVADA = "PALABRA_RESERVADA"
    IDENTIFICADOR = "IDENTIFICADOR"
    CADENA = "CADENA"
    ENTERO = "ENTERO"
    IGUALDAD = "IGUALDAD"
    SALTO_LINEA = "SALTO_LINEA"
    EOF = "EOF"


#: Comandos y conectores del lenguaje.
PALABRAS_CLAVE: frozenset[str] = frozenset(
    {
        "ENCENDER",
        "APAGAR",
        "ACTIVAR",
        "DESACTIVAR",
        "CONSULTAR",
        "LISTAR",
        "DISPOSITIVOS",
        "NOTIFICAR",
        "ENVIAR",
        "CORREO",
        "A",
        "MENSAJE",
        "SI",
        "ENTONCES",
        "CREAR",
        "DISPOSITIVO",
        "TIPO",
        "NOMBRE",
        "UBICACION",
        "ACTUALIZAR",
        "ELIMINAR",
        "CONFIGURAR",
        "TEMPERATURA",
        "MODO",
        "FRIO",
        "VENTILACION",
        "AUTOMATICO",
    }
)

#: Tipos de dispositivo de la producción ``tipo_dispositivo``.
TIPOS_DISPOSITIVO: frozenset[str] = frozenset(
    {"LED", "ALARMA", "VENTILADOR", "CLIMA"}
)

#: Literales de la producción ``estado``.
ESTADOS: frozenset[str] = frozenset(
    {"ENCENDIDO", "APAGADO", "ACTIVADA", "DESACTIVADA"}
)

#: Conjunto cerrado de palabras reservadas (comandos, conectores, tipos y estados).
PALABRAS_RESERVADAS: frozenset[str] = (
    PALABRAS_CLAVE | TIPOS_DISPOSITIVO | ESTADOS
)

#: Código de error para un carácter que no pertenece al lenguaje.
LEX_INVALID_CHARACTER = "LEX_INVALID_CHARACTER"

#: Código de error para una cadena sin comilla de cierre.
LEX_UNTERMINATED_STRING = "LEX_UNTERMINATED_STRING"


@dataclass(frozen=True, slots=True)
class Token:
    """Un token del lenguaje.

    :param type: tipo de token.
    :param lexeme: texto exacto reconocido (las cadenas incluyen las comillas).
    :param line: línea donde inicia el token (base 1).
    :param column: columna donde inicia el token (base 1).
    """

    type: TokenType
    lexeme: str
    line: int
    column: int

    def to_dict(self) -> dict[str, object]:
        """Devuelve el token como un diccionario serializable a JSON."""
        return {
            "type": self.type.value,
            "lexeme": self.lexeme,
            "line": self.line,
            "column": self.column,
        }


@dataclass(frozen=True, slots=True)
class LexicalError:
    """Error léxico con el formato del contrato de API."""

    code: str
    message: str
    line: int
    column: int
    stage: str = "LEXICAL"

    def to_dict(self) -> dict[str, object]:
        """Devuelve el error con los campos ``stage``, ``line``, ``column``..."""
        return {
            "stage": self.stage,
            "line": self.line,
            "column": self.column,
            "code": self.code,
            "message": self.message,
        }


class LexerError(Exception):
    """Error léxico que impide producir tokens.

    ``errors`` conserva todos los errores detectados.  ``to_dict()`` devuelve
    el primero con el formato del contrato de API, que es el que consumirá la
    capa HTTP.
    """

    def __init__(self, errors: list[LexicalError] | tuple[LexicalError, ...]):
        if not errors:
            raise ValueError("LexerError requiere al menos un error")
        self.errors: tuple[LexicalError, ...] = tuple(errors)
        super().__init__(self.errors[0].message)

    @property
    def error(self) -> LexicalError:
        """Primer error léxico detectado."""
        return self.errors[0]

    @property
    def code(self) -> str:
        """Código del primer error léxico."""
        return self.error.code

    @property
    def line(self) -> int:
        """Línea del primer error léxico."""
        return self.error.line

    @property
    def column(self) -> int:
        """Columna del primer error léxico."""
        return self.error.column

    def to_dict(self) -> dict[str, object]:
        """Devuelve el primer error con el formato del contrato de API."""
        return self.error.to_dict()

    def to_list(self) -> list[dict[str, object]]:
        """Devuelve todos los errores detectados."""
        return [error.to_dict() for error in self.errors]


class Lexer:
    """Analizador léxico de una entrada de texto.

    Uso::

        lexer = Lexer("ENCENDER led1")
        tokens = lexer.tokenize()

    ``tokenize`` puede invocarse más de una vez sobre la misma instancia: cada
    llamada reinicia el recorrido.
    """

    def __init__(self, source: str):
        if not isinstance(source, str):
            raise TypeError("El texto de entrada debe ser una cadena")
        self.source = source

    # -- API pública -----------------------------------------------------

    def tokenize(self) -> list[Token]:
        """Convierte ``source`` en tokens.

        :raises LexerError: si hay al menos un error léxico.  En ese caso no
            se devuelve ningún token.
        """
        self._position = 0
        self._line = 1
        self._column = 1
        tokens: list[Token] = []
        errors: list[LexicalError] = []

        while not self._at_end:
            char = self._current
            if char in " \t":
                self._advance()
            elif char in "\r\n":
                tokens.append(self._newline_token())
            elif char == '"':
                token = self._scan_string(errors)
                if token is None:
                    # Una cadena sin cerrar consume el resto de la entrada;
                    # no tiene sentido seguir buscando errores después.
                    break
                tokens.append(token)
            elif char == "=":
                token = self._scan_equality(errors)
                if token is not None:
                    tokens.append(token)
            elif _is_ascii_letter(char):
                tokens.append(self._scan_identifier())
            elif _is_ascii_digit(char):
                tokens.append(self._scan_integer())
            else:
                errors.append(
                    LexicalError(
                        code=LEX_INVALID_CHARACTER,
                        message=f"Carácter {char!r} no reconocido",
                        line=self._line,
                        column=self._column,
                    )
                )
                self._advance()

        tokens.append(
            Token(
                type=TokenType.EOF,
                lexeme="",
                line=self._line,
                column=self._column,
            )
        )

        if errors:
            raise LexerError(errors)
        return tokens

    # -- Estado del recorrido -------------------------------------------

    @property
    def _at_end(self) -> bool:
        return self._position >= len(self.source)

    @property
    def _current(self) -> str:
        return self.source[self._position]

    @property
    def _next(self) -> str | None:
        siguiente = self._position + 1
        if siguiente >= len(self.source):
            return None
        return self.source[siguiente]

    def _advance(self) -> None:
        """Consume un carácter y actualiza la columna."""
        self._position += 1
        self._column += 1

    # -- Reconocimiento de tokens ---------------------------------------

    def _newline_token(self) -> Token:
        line, column = self._line, self._column
        start = self._position

        if self._current == "\r":
            self._position += 1
            if not self._at_end and self._current == "\n":
                self._position += 1
        else:
            self._position += 1

        self._line += 1
        self._column = 1
        return Token(
            type=TokenType.SALTO_LINEA,
            lexeme=self.source[start : self._position],
            line=line,
            column=column,
        )

    def _scan_identifier(self) -> Token:
        line, column = self._line, self._column
        start = self._position
        while not self._at_end and _is_identifier_part(self._current):
            self._advance()

        lexeme = self.source[start : self._position]
        token_type = (
            TokenType.PALABRA_RESERVADA
            if lexeme in PALABRAS_RESERVADAS
            else TokenType.IDENTIFICADOR
        )
        return Token(
            type=token_type, lexeme=lexeme, line=line, column=column
        )

    def _scan_integer(self) -> Token:
        line, column = self._line, self._column
        start = self._position
        while not self._at_end and _is_ascii_digit(self._current):
            self._advance()
        return Token(
            type=TokenType.ENTERO,
            lexeme=self.source[start : self._position],
            line=line,
            column=column,
        )

    def _scan_equality(
        self, errors: list[LexicalError]
    ) -> Token | None:
        line, column = self._line, self._column
        if self._next == "=":
            self._advance()
            self._advance()
            return Token(
                type=TokenType.IGUALDAD,
                lexeme="==",
                line=line,
                column=column,
            )

        errors.append(
            LexicalError(
                code=LEX_INVALID_CHARACTER,
                message="Carácter '=' no reconocido",
                line=line,
                column=column,
            )
        )
        self._advance()
        return None

    def _scan_string(
        self, errors: list[LexicalError]
    ) -> Token | None:
        line, column = self._line, self._column
        start = self._position
        self._advance()  # comilla de apertura

        while not self._at_end:
            char = self._current
            if char == '"':
                self._advance()
                return Token(
                    type=TokenType.CADENA,
                    lexeme=self.source[start : self._position],
                    line=line,
                    column=column,
                )
            if char in "\r\n":
                break
            self._advance()

        errors.append(
            LexicalError(
                code=LEX_UNTERMINATED_STRING,
                message="Cadena sin comilla de cierre",
                line=line,
                column=column,
            )
        )
        return None


def tokenize(source: str) -> list[Token]:
    """Atajo para analizar ``source`` con una instancia nueva de :class:`Lexer`.

    :raises LexerError: si hay errores léxicos; no se devuelven tokens.
    """
    return Lexer(source).tokenize()


def _is_ascii_letter(char: str) -> bool:
    return ("a" <= char <= "z") or ("A" <= char <= "Z")


def _is_ascii_digit(char: str) -> bool:
    return "0" <= char <= "9"


def _is_identifier_part(char: str) -> bool:
    return _is_ascii_letter(char) or _is_ascii_digit(char) or char == "_"
