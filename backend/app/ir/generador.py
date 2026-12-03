"""Generador de representación intermedia (IR) de CommandFlow.

Traduce un AST **ya validado** a una lista de cadenas, una instrucción por
elemento y terminada siempre en ``HALT``.  No revalida la semántica ni toca
la base de datos: eso corresponde a las fases anteriores y a la API.

Mapeo de estados del lenguaje a la IR: ``ENCENDIDO`` y ``ACTIVADA`` se
traducen a ``ON``; ``APAGADO`` y ``DESACTIVADA`` a ``OFF``.

Ejemplo::

    generar_ir(parse_text("ENCENDER led1"))
    # ["SET_STATE led1 ON", "HALT"]

La conveniencia :func:`generar_ir_texto` ejecuta lexer, parser, análisis
semántico, generación de IR y optimización, propagando los errores de cada
fase sin llegar a la siguiente.
"""

from __future__ import annotations

from app.parser import (
    Activar,
    Apagar,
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
    parse_text,
)
from app.semantico import validar
from app.semantico.tabla import TablaSimbolos

from app.ir.optimizador import optimizar

#: Estados del lenguaje que representan un dispositivo encendido/activo.
ESTADOS_ON: frozenset[str] = frozenset({"ENCENDIDO", "ACTIVADA"})

#: Estados del lenguaje que representan un dispositivo apagado/inactivo.
ESTADOS_OFF: frozenset[str] = frozenset({"APAGADO", "DESACTIVADA"})


def _estado_ir(estado: str) -> str:
    """Convierte un estado del lenguaje al estado de la IR (``ON``/``OFF``)."""
    if estado in ESTADOS_ON:
        return "ON"
    if estado in ESTADOS_OFF:
        return "OFF"
    raise ValueError(f"Estado desconocido en el AST: {estado!r}")


def _citar(valor: str) -> str:
    """Devuelve ``valor`` entre comillas dobles para la IR."""
    escapado = valor.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escapado}"'


class GeneradorIR:
    """Traduce instrucciones del AST a cadenas de IR.

    Los temporales (``t1``, ``t2``, ...) y las etiquetas (``L1``, ``L2``,
    ...) se numeran de forma global dentro del programa para que no se
    repitan entre condicionales.
    """

    def __init__(self) -> None:
        self._temporales = 0
        self._etiquetas = 0

    def generar(self, programa: Programa | Nodo) -> list[str]:
        """Genera la IR completa, incluyendo ``HALT`` al final."""
        if isinstance(programa, Programa):
            instrucciones = programa.instrucciones
        else:
            instrucciones = (programa,)

        ir: list[str] = []
        for instruccion in instrucciones:
            ir.extend(self._generar_instruccion(instruccion))
        ir.append("HALT")
        return ir

    def _nuevo_temporal(self) -> str:
        self._temporales += 1
        return f"t{self._temporales}"

    def _nueva_etiqueta(self) -> str:
        self._etiquetas += 1
        return f"L{self._etiquetas}"

    def _generar_instruccion(self, nodo: Nodo) -> list[str]:
        if isinstance(nodo, (Encender, Activar)):
            return [f"SET_STATE {nodo.identificador} ON"]
        if isinstance(nodo, (Apagar, Desactivar)):
            return [f"SET_STATE {nodo.identificador} OFF"]
        if isinstance(nodo, Consultar):
            return [f"GET_STATE {nodo.identificador}"]
        if isinstance(nodo, Listar):
            return ["LIST_DEVICES"]
        if isinstance(nodo, Notificar):
            return [f"NOTIFY {_citar(nodo.mensaje)}"]
        if isinstance(nodo, EnviarCorreo):
            return [
                f"SEND_EMAIL {_citar(nodo.destinatario)} "
                f"{_citar(nodo.mensaje)}"
            ]
        if isinstance(nodo, CreateDevice):
            partes = [
                "CREATE_DEVICE",
                nodo.identificador,
                nodo.tipo,
                _citar(nodo.nombre),
            ]
            if nodo.ubicacion is not None:
                partes.append(_citar(nodo.ubicacion))
            return [" ".join(partes)]
        if isinstance(nodo, UpdateDevice):
            return [
                f"UPDATE_DEVICE {nodo.identificador} {nodo.campo} "
                f"{_citar(nodo.valor)}"
            ]
        if isinstance(nodo, DeleteDevice):
            return [f"DELETE_DEVICE {nodo.identificador}"]
        if isinstance(nodo, ConfigureClimate):
            return [
                f"SET_PROPERTY {nodo.identificador} {nodo.propiedad} "
                f"{nodo.valor}"
            ]
        if isinstance(nodo, Condicional):
            return self._generar_condicional(nodo)
        raise ValueError(
            f"Nodo de AST no soportado por el generador de IR: "
            f"{type(nodo).__name__}"
        )

    def _generar_condicional(self, nodo: Condicional) -> list[str]:
        condicion = nodo.condicion
        temporal_estado = self._nuevo_temporal()
        temporal_comparacion = self._nuevo_temporal()
        etiqueta = self._nueva_etiqueta()

        return [
            f"GET_STATE {condicion.identificador} -> {temporal_estado}",
            f"COMPARE {temporal_estado} == "
            f"{_estado_ir(condicion.estado)} -> {temporal_comparacion}",
            f"JUMP_IF_FALSE {temporal_comparacion} {etiqueta}",
            *self._generar_instruccion(nodo.instruccion),
            f"{etiqueta}:",
        ]


def generar_ir(programa: Programa | Nodo) -> list[str]:
    """Traduce un programa (o una instrucción) del AST a IR sin optimizar."""
    return GeneradorIR().generar(programa)


def generar_ir_texto(texto: str, tabla: TablaSimbolos | None = None) -> list[str]:
    """Ejecuta lexer, parser, semántica, IR y optimización sobre ``texto``.

    Los errores de cada fase se propagan sin llegar a las siguientes.  El
    resultado es la IR ya optimizada que consume el ejecutor.

    ``tabla`` es la tabla de símbolos contra la que se valida: si se omite
    se usa la inicial (los 5 dispositivos de la Tabla 8).  La API pasa la
    tabla construida desde el estado actual para que los dispositivos
    creados o eliminados en peticiones anteriores se tengan en cuenta
    (issue #11).
    """
    programa = parse_text(texto)
    validar(programa, tabla)
    return optimizar(generar_ir(programa))


#: Alias de conveniencia para el pipeline completo.
compilar_texto = generar_ir_texto
compilar = generar_ir_texto

__all__ = [
    "ESTADOS_OFF",
    "ESTADOS_ON",
    "GeneradorIR",
    "compilar",
    "compilar_texto",
    "generar_ir",
    "generar_ir_texto",
]
