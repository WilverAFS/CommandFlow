"""Optimizador de la representación intermedia de CommandFlow.

Aplica dos transformaciones que conservan el comportamiento observable:

1. **Instrucciones redundantes.**  Dos escrituras idénticas consecutivas
   sobre el mismo objetivo se reducen a una.  ``SET_STATE`` es idempotente y
   no produce efectos adicionales por ejecución, y lo mismo ocurre con
   ``SET_PROPERTY`` cuando coinciden dispositivo, propiedad y valor.

2. **Asignaciones sobrescritas.**  Si una escritura se sigue de otra
   escritura al mismo objetivo sin ninguna lectura ni efecto observable en
   medio, la primera se elimina y queda la última.  El valor intermedio
   nunca se observa, así que el estado final y los efectos externos son los
   mismos.  Aplica a ``SET_STATE`` (mismo dispositivo) y a ``SET_PROPERTY``
   (mismo dispositivo y propiedad).

Barreras: ``SEND_EMAIL``, ``NOTIFY``, ``CREATE_DEVICE`` y ``DELETE_DEVICE``
tienen efectos externos observables y nunca se eliminan ni se reordenan.
Tampoco se elimina una escritura si entre ella y la siguiente escritura del
mismo objetivo hay una etiqueta, un salto, una comparación, un ``LIST_DEVICES``,
una lectura del dispositivo, un ``UPDATE_DEVICE`` del mismo dispositivo,
``HALT`` o una instrucción desconocida.  Un ``GET_STATE`` de otro dispositivo
sí permite la optimización porque no observa el objetivo escrito.

Cada transformación queda registrada en :func:`optimizar_detallado`, que
conserva además la IR original para pruebas y documentación.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

#: Instrucciones con efectos externos que nunca se eliminan ni se reordenan.
BARRERAS: frozenset[str] = frozenset(
    {"SEND_EMAIL", "NOTIFY", "CREATE_DEVICE", "DELETE_DEVICE", "HALT"}
)

#: Instrucciones de lectura/control que bloquean cualquier escritura.
_LECTURAS_GLOBALES: frozenset[str] = frozenset(
    {"COMPARE", "JUMP_IF_FALSE", "LIST_DEVICES"}
)

#: Nombre de la primera regla, para el registro de transformaciones.
REGLA_REDUNDANTE = "redundante"
#: Nombre de la segunda regla, para el registro de transformaciones.
REGLA_SOBRESCRITA = "sobrescrita"

Objetivo = tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Transformacion:
    """Registro de una instrucción eliminada por el optimizador."""

    regla: str
    posicion: int
    instruccion: str
    reemplazada_por: str


@dataclass(frozen=True, slots=True)
class ResultadoOptimizacion:
    """Resultado detallado: IR original, IR optimizada y transformaciones."""

    ir_original: tuple[str, ...]
    ir_optimizada: tuple[str, ...]
    transformaciones: tuple[Transformacion, ...]


def _es_etiqueta(instruccion: str) -> bool:
    """Una etiqueta es un elemento propio de la forma ``L1:``."""
    limpia = instruccion.strip()
    return limpia.endswith(":") and " " not in limpia


def _objetivo(instruccion: str) -> Objetivo | None:
    """Devuelve la clave del objetivo escrito, o ``None`` si no es escritura."""
    partes = instruccion.split()
    if not partes:
        return None
    if partes[0] == "SET_STATE" and len(partes) == 3:
        return ("estado", partes[1])
    if partes[0] == "SET_PROPERTY" and len(partes) == 4:
        return ("propiedad", partes[1], partes[2])
    return None


def _dispositivo(objetivo: Objetivo) -> str:
    """Identificador del dispositivo afectado por un objetivo de escritura."""
    return objetivo[1]


def _bloquea(instruccion: str, objetivo: Objetivo) -> bool:
    """Indica si ``instruccion`` impide eliminar una escritura anterior.

    Las escrituras a otros objetivos no bloquean; las lecturas solo bloquean
    cuando observan el mismo dispositivo.  Ante una instrucción desconocida se
    actúa de forma conservadora y se bloquea la optimización.
    """
    if _es_etiqueta(instruccion):
        return True

    partes = instruccion.split()
    if not partes:
        return True

    operacion = partes[0]
    if operacion in BARRERAS or operacion in _LECTURAS_GLOBALES:
        return True

    if operacion == "GET_STATE":
        return len(partes) >= 2 and partes[1] == _dispositivo(objetivo)

    if operacion == "UPDATE_DEVICE":
        return len(partes) >= 2 and partes[1] == _dispositivo(objetivo)

    if operacion in {"SET_STATE", "SET_PROPERTY"}:
        # Las escrituras a otros dispositivos u otras propiedades no
        # bloquean; el objetivo se comparó antes de llegar aquí.
        return _objetivo(instruccion) is None

    # DELETE_DEVICE y CREATE_DEVICE ya están en BARRERAS.  Cualquier otra
    # instrucción (incluido un límite de transacción desconocido) bloquea.
    return True


def _buscar_reemplazo(
    instrucciones: Sequence[str], posicion: int, objetivo: Objetivo
) -> str | None:
    """Busca la escritura posterior que sobrescribe a la de ``posicion``."""
    for instruccion in instrucciones[posicion + 1 :]:
        if _objetivo(instruccion) == objetivo:
            return instruccion
        if _bloquea(instruccion, objetivo):
            return None
    return None


def optimizar_detallado(
    ir: Iterable[str],
) -> ResultadoOptimizacion:
    """Optimiza ``ir`` y devuelve la traza de las transformaciones aplicadas."""
    original = tuple(ir)
    optimizada: list[str] = []
    transformaciones: list[Transformacion] = []

    for posicion, instruccion in enumerate(original):
        objetivo = _objetivo(instruccion)
        if objetivo is None:
            optimizada.append(instruccion)
            continue

        reemplazo = _buscar_reemplazo(original, posicion, objetivo)
        if reemplazo is None:
            optimizada.append(instruccion)
            continue

        regla = (
            REGLA_REDUNDANTE
            if reemplazo == instruccion
            else REGLA_SOBRESCRITA
        )
        transformaciones.append(
            Transformacion(
                regla=regla,
                posicion=posicion,
                instruccion=instruccion,
                reemplazada_por=reemplazo,
            )
        )

    return ResultadoOptimizacion(
        ir_original=original,
        ir_optimizada=tuple(optimizada),
        transformaciones=tuple(transformaciones),
    )


def optimizar(ir: Iterable[str]) -> list[str]:
    """Devuelve la IR optimizada como lista de cadenas."""
    return list(optimizar_detallado(ir).ir_optimizada)


__all__ = [
    "BARRERAS",
    "Objetivo",
    "REGLA_REDUNDANTE",
    "REGLA_SOBRESCRITA",
    "ResultadoOptimizacion",
    "Transformacion",
    "optimizar",
    "optimizar_detallado",
]
