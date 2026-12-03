"""Analizador sintáctico de CommandFlow.

El parser consume la lista de tokens del lexer (issue #1) y construye el AST.
Solo valida la estructura de la gramática; la existencia de dispositivos y la
compatibilidad de operaciones son responsabilidad del análisis semántico
(issues #3 y #4).

Decisiones documentadas:

* Las líneas vacías se ignoran.  Los saltos de línea al inicio, al final o
  repetidos no son un error: únicamente separan instrucciones.
* El anidamiento de condicionales se limita a uno.  La acción de un ``SI`` no
  puede ser otro ``SI``; si aparece, se reporta como error sintáctico.
* El ``stage`` de los errores es ``SYNTACTIC``, como define el contrato de API
  (el ejemplo del issue usa ``SYNTAX``, pero el contrato manda).
"""

from __future__ import annotations

from collections.abc import Sequence

from app.lexer import (
    ESTADOS,
    TIPOS_DISPOSITIVO,
    Token,
    TokenType,
    tokenize,
)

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
    Listar,
    Nodo,
    Notificar,
    Programa,
    UpdateDevice,
)

#: Código de error para un token que no encaja con la gramática.
SIN_UNEXPECTED_TOKEN = "SIN_UNEXPECTED_TOKEN"

#: Código de error para una instrucción a la que le faltan elementos.
SIN_INCOMPLETE_INSTRUCTION = "SIN_INCOMPLETE_INSTRUCTION"

#: Etapa del contrato de API para los errores sintácticos.
STAGE_SYNTACTIC = "SYNTACTIC"

#: Modos válidos de la producción ``modo_clima``.
MODOS_CLIMA: frozenset[str] = frozenset(
    {"FRIO", "VENTILACION", "AUTOMATICO"}
)

_CONTROLES: dict[str, type[Nodo]] = {
    "ENCENDER": Encender,
    "APAGAR": Apagar,
    "ACTIVAR": Activar,
    "DESACTIVAR": Desactivar,
}


class ParserError(Exception):
    """Error sintáctico con el formato del contrato de API."""

    def __init__(
        self,
        code: str,
        message: str,
        line: int,
        column: int,
        stage: str = STAGE_SYNTACTIC,
    ):
        self.code = code
        self.message = message
        self.line = line
        self.column = column
        self.stage = stage
        super().__init__(message)

    def to_dict(self) -> dict[str, object]:
        """Devuelve el error con los campos del contrato de API."""
        return {
            "stage": self.stage,
            "line": self.line,
            "column": self.column,
            "code": self.code,
            "message": self.message,
        }


class Parser:
    """Parser descendente recursivo para la gramática de CommandFlow."""

    def __init__(self, tokens: Sequence[Token]):
        self._tokens = _asegurar_eof(list(tokens))
        self._position = 0

    # -- API pública -----------------------------------------------------

    def parse(self) -> Programa:
        """Construye y devuelve el nodo :class:`Programa`."""
        self._position = 0
        instrucciones: list[Nodo] = []

        self._saltar_saltos_linea()
        inicio = self._actual
        while not self._es_fin:
            instrucciones.append(self._parse_instruccion())
            if self._es_fin:
                break
            if self._actual.type is TokenType.SALTO_LINEA:
                self._saltar_saltos_linea()
                continue
            raise self._inesperado(
                f"Token inesperado {_describir(self._actual)}; "
                "se esperaba un salto de línea o fin de entrada"
            )

        if instrucciones:
            line, column = instrucciones[0].line, instrucciones[0].column
        else:
            line, column = inicio.line, inicio.column
        return Programa(tuple(instrucciones), line, column)

    # -- Estado del recorrido -------------------------------------------

    @property
    def _actual(self) -> Token:
        return self._tokens[self._position]

    @property
    def _es_fin(self) -> bool:
        return self._actual.type is TokenType.EOF

    def _avanzar(self) -> Token:
        token = self._actual
        if not self._es_fin:
            self._position += 1
        return token

    def _saltar_saltos_linea(self) -> None:
        while self._actual.type is TokenType.SALTO_LINEA:
            self._avanzar()

    # -- Instrucciones ---------------------------------------------------

    def _parse_instruccion(self, permitir_condicional: bool = True) -> Nodo:
        token = self._actual

        if token.type is TokenType.SALTO_LINEA or token.type is TokenType.EOF:
            raise self._incompleta("Se esperaba una instrucción")

        if token.type is not TokenType.PALABRA_RESERVADA:
            raise self._inesperado(
                f"Token inesperado {_describir(token)}; "
                "se esperaba una instrucción"
            )

        lexema = token.lexeme
        if lexema in _CONTROLES:
            return self._parse_control()
        if lexema == "CONSULTAR":
            return self._parse_consulta()
        if lexema == "LISTAR":
            return self._parse_listar()
        if lexema == "CREAR":
            return self._parse_crear()
        if lexema == "ACTUALIZAR":
            return self._parse_actualizar()
        if lexema == "ELIMINAR":
            return self._parse_eliminar()
        if lexema == "CONFIGURAR":
            return self._parse_configurar()
        if lexema == "NOTIFICAR":
            return self._parse_notificar()
        if lexema == "ENVIAR":
            return self._parse_enviar_correo()
        if lexema == "SI":
            if not permitir_condicional:
                raise self._inesperado(
                    "El condicional no puede anidarse; "
                    "se esperaba una instrucción simple después de ENTONCES"
                )
            return self._parse_condicional()

        raise self._inesperado(
            f"Token inesperado {_describir(token)}; "
            "se esperaba una instrucción"
        )

    def _parse_control(self) -> Nodo:
        token = self._actual
        clase = _CONTROLES[token.lexeme]
        self._avanzar()
        identificador = self._esperar_identificador()
        return clase(identificador.lexeme, token.line, token.column)

    def _parse_consulta(self) -> Nodo:
        # CONSULTAR se maneja igual que un control, pero el nodo es Consultar.
        token = self._actual
        self._avanzar()
        identificador = self._esperar_identificador()
        return Consultar(identificador.lexeme, token.line, token.column)

    def _parse_listar(self) -> Nodo:
        token = self._esperar_palabra("LISTAR")
        self._esperar_palabra("DISPOSITIVOS")
        return Listar(token.line, token.column)

    def _parse_crear(self) -> Nodo:
        token = self._esperar_palabra("CREAR")
        self._esperar_palabra("DISPOSITIVO")
        identificador = self._esperar_identificador()

        self._esperar_palabra("TIPO")
        tipo = self._esperar_palabra_en(
            TIPOS_DISPOSITIVO,
            "Se esperaba un tipo de dispositivo "
            "(LED, ALARMA, VENTILADOR o CLIMA)",
        )

        self._esperar_palabra("NOMBRE")
        nombre = self._esperar_cadena()

        ubicacion: str | None = None
        if self._es_palabra("UBICACION"):
            self._avanzar()
            ubicacion = self._esperar_cadena()

        return CreateDevice(
            identificador.lexeme,
            tipo.lexeme,
            nombre,
            ubicacion,
            token.line,
            token.column,
        )

    def _parse_actualizar(self) -> Nodo:
        token = self._esperar_palabra("ACTUALIZAR")
        self._esperar_palabra("DISPOSITIVO")
        identificador = self._esperar_identificador()

        campo = self._esperar_palabra_en(
            frozenset({"NOMBRE", "UBICACION"}),
            "Se esperaba el campo NOMBRE o UBICACION",
        )
        valor = self._esperar_cadena()
        return UpdateDevice(
            identificador.lexeme,
            campo.lexeme,
            valor,
            token.line,
            token.column,
        )

    def _parse_eliminar(self) -> Nodo:
        token = self._esperar_palabra("ELIMINAR")
        self._esperar_palabra("DISPOSITIVO")
        identificador = self._esperar_identificador()
        return DeleteDevice(
            identificador.lexeme, token.line, token.column
        )

    def _parse_configurar(self) -> Nodo:
        token = self._esperar_palabra("CONFIGURAR")
        identificador = self._esperar_identificador()

        if self._es_palabra("TEMPERATURA"):
            self._avanzar()
            propiedad = "TEMPERATURA"
            valor: int | str = self._esperar_entero()
        elif self._es_palabra("MODO"):
            self._avanzar()
            propiedad = "MODO"
            valor = self._esperar_palabra_en(
                MODOS_CLIMA,
                "Se esperaba un modo de clima "
                "(FRIO, VENTILACION o AUTOMATICO)",
            ).lexeme
        else:
            if (
                self._actual.type is TokenType.SALTO_LINEA
                or self._actual.type is TokenType.EOF
            ):
                raise self._incompleta("Se esperaba TEMPERATURA o MODO")
            raise self._inesperado(
                f"Token inesperado {_describir(self._actual)}; "
                "se esperaba TEMPERATURA o MODO"
            )

        return ConfigureClimate(
            identificador.lexeme,
            propiedad,
            valor,
            token.line,
            token.column,
        )

    def _parse_notificar(self) -> Nodo:
        token = self._esperar_palabra("NOTIFICAR")
        mensaje = self._esperar_cadena()
        return Notificar(mensaje, token.line, token.column)

    def _parse_enviar_correo(self) -> Nodo:
        token = self._esperar_palabra("ENVIAR")
        self._esperar_palabra("CORREO")
        self._esperar_palabra("A")
        destinatario = self._esperar_cadena()
        self._esperar_palabra("MENSAJE")
        mensaje = self._esperar_cadena()
        return EnviarCorreo(
            destinatario, mensaje, token.line, token.column
        )

    def _parse_condicional(self) -> Nodo:
        token = self._esperar_palabra("SI")
        identificador = self._esperar_identificador()
        self._esperar_igualdad()
        estado = self._esperar_palabra_en(
            ESTADOS,
            "Se esperaba un estado "
            "(ENCENDIDO, APAGADO, ACTIVADA o DESACTIVADA)",
        )
        self._esperar_palabra("ENTONCES")
        instruccion = self._parse_instruccion(permitir_condicional=False)

        condicion = ComparacionEstado(
            identificador.lexeme,
            "==",
            estado.lexeme,
            identificador.line,
            identificador.column,
        )
        return Condicional(
            condicion, instruccion, token.line, token.column
        )

    # -- Expectativas de tokens -----------------------------------------

    def _es_palabra(self, lexema: str) -> bool:
        token = self._actual
        return (
            token.type is TokenType.PALABRA_RESERVADA
            and token.lexeme == lexema
        )

    def _esperar_palabra(self, lexema: str) -> Token:
        token = self._actual
        if token.type is TokenType.SALTO_LINEA or token.type is TokenType.EOF:
            raise self._incompleta(f"Se esperaba '{lexema}'")
        if not self._es_palabra(lexema):
            raise self._inesperado(
                f"Se esperaba '{lexema}' y se encontró "
                f"{_describir(token)}"
            )
        return self._avanzar()

    def _esperar_palabra_en(
        self, permitidas: frozenset[str], mensaje: str
    ) -> Token:
        token = self._actual
        if token.type is TokenType.SALTO_LINEA or token.type is TokenType.EOF:
            raise self._incompleta(mensaje)
        if (
            token.type is not TokenType.PALABRA_RESERVADA
            or token.lexeme not in permitidas
        ):
            raise self._inesperado(
                f"{mensaje}; se encontró {_describir(token)}"
            )
        return self._avanzar()

    def _esperar_identificador(self) -> Token:
        token = self._actual
        if token.type is TokenType.SALTO_LINEA or token.type is TokenType.EOF:
            raise self._incompleta(
                "Se esperaba un identificador de dispositivo"
            )
        if token.type is not TokenType.IDENTIFICADOR:
            raise self._inesperado(
                "Se esperaba un identificador de dispositivo y se "
                f"encontró {_describir(token)}"
            )
        return self._avanzar()

    def _esperar_cadena(self) -> str:
        token = self._actual
        if token.type is TokenType.SALTO_LINEA or token.type is TokenType.EOF:
            raise self._incompleta("Se esperaba una cadena entre comillas")
        if token.type is not TokenType.CADENA:
            raise self._inesperado(
                "Se esperaba una cadena entre comillas y se encontró "
                f"{_describir(token)}"
            )
        return self._avanzar().lexeme[1:-1]

    def _esperar_entero(self) -> int:
        token = self._actual
        if token.type is TokenType.SALTO_LINEA or token.type is TokenType.EOF:
            raise self._incompleta("Se esperaba un número entero")
        if token.type is not TokenType.ENTERO:
            raise self._inesperado(
                "Se esperaba un número entero y se encontró "
                f"{_describir(token)}"
            )
        return int(self._avanzar().lexeme)

    def _esperar_igualdad(self) -> Token:
        token = self._actual
        if token.type is TokenType.SALTO_LINEA or token.type is TokenType.EOF:
            raise self._incompleta("Se esperaba el operador '=='")
        if token.type is not TokenType.IGUALDAD:
            raise self._inesperado(
                "Se esperaba el operador '==' y se encontró "
                f"{_describir(token)}"
            )
        return self._avanzar()

    # -- Constructores de errores ---------------------------------------

    def _inesperado(self, mensaje: str) -> ParserError:
        token = self._actual
        return ParserError(
            code=SIN_UNEXPECTED_TOKEN,
            message=mensaje,
            line=token.line,
            column=token.column,
        )

    def _incompleta(self, mensaje: str) -> ParserError:
        token = self._actual
        return ParserError(
            code=SIN_INCOMPLETE_INSTRUCTION,
            message=f"Instrucción incompleta: {mensaje}",
            line=token.line,
            column=token.column,
        )


def parse(tokens: Sequence[Token]) -> Programa:
    """Convierte una lista de tokens del lexer en un :class:`Programa`."""
    return Parser(tokens).parse()


def parse_text(texto: str) -> Programa:
    """Ejecuta el lexer y luego el parser sobre ``texto``.

    Los errores léxicos se propagan como :class:`LexerError`; en ese caso el
    parser no llega a ejecutarse.
    """
    return parse(tokenize(texto))


def _asegurar_eof(tokens: list[Token]) -> list[Token]:
    """Añade un EOF defensivo si el llamador no lo incluyó."""
    if not tokens:
        return [Token(TokenType.EOF, "", 1, 1)]
    if tokens[-1].type is TokenType.EOF:
        return tokens
    ultimo = tokens[-1]
    return [
        *tokens,
        Token(
            TokenType.EOF,
            "",
            ultimo.line,
            ultimo.column + len(ultimo.lexeme),
        ),
    ]


def _describir(token: Token) -> str:
    if token.type is TokenType.EOF:
        return "fin de entrada"
    if token.type is TokenType.SALTO_LINEA:
        return "salto de línea"
    return repr(token.lexeme)


__all__ = [
    "MODOS_CLIMA",
    "Parser",
    "ParserError",
    "SIN_INCOMPLETE_INSTRUCTION",
    "SIN_UNEXPECTED_TOKEN",
    "STAGE_SYNTACTIC",
    "parse",
    "parse_text",
]
