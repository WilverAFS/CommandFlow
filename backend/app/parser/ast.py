"""Nodos del árbol sintáctico abstracto (AST) de CommandFlow.

Cada nodo es una dataclass inmutable que conserva la intención estructural de
la instrucción y descarta detalles léxicos como espacios o las comillas de las
cadenas.  Los nodos llevan la línea y la columna del token que los originó.

Los nombres de las clases siguen el issue #2: ``Programa``, ``Encender``,
``Apagar``, ``Activar``, ``Desactivar``, ``Consultar``, ``Listar``,
``Notificar``, ``EnviarCorreo``, ``Condicional``, ``CreateDevice``,
``UpdateDevice``, ``DeleteDevice`` y ``ConfigureClimate``.  La condición del
condicional se modela con ``ComparacionEstado``.

Se incluyen propiedades alias (por ejemplo ``device_id`` o ``id``) para que la
siguiente etapa pueda leer el AST con la nomenclatura del documento sin perder
la nomenclatura en español usada por el resto del motor.
"""

from __future__ import annotations

from dataclasses import dataclass, fields
from typing import Any


class Nodo:
    """Clase base de todos los nodos del AST."""

    line: int
    column: int

    def to_dict(self) -> dict[str, Any]:
        """Serializa el nodo (y sus nodos hijos) a estructuras JSON."""
        data: dict[str, Any] = {"type": type(self).__name__}
        for campo in fields(self):
            data[campo.name] = _serializar(getattr(self, campo.name))
        return data


def _serializar(valor: Any) -> Any:
    if isinstance(valor, Nodo):
        return valor.to_dict()
    if isinstance(valor, tuple):
        return [_serializar(item) for item in valor]
    if isinstance(valor, list):
        return [_serializar(item) for item in valor]
    return valor


@dataclass(frozen=True, slots=True)
class Programa(Nodo):
    """Programa completo: una secuencia de instrucciones."""

    instrucciones: tuple[Nodo, ...]
    line: int = 1
    column: int = 1

    @property
    def instructions(self) -> tuple[Nodo, ...]:
        """Alias en inglés usado por la documentación del AST."""
        return self.instrucciones


@dataclass(frozen=True, slots=True)
class Encender(Nodo):
    """``ENCENDER <identificador>``."""

    identificador: str
    line: int = 1
    column: int = 1

    @property
    def device_id(self) -> str:
        return self.identificador


@dataclass(frozen=True, slots=True)
class Apagar(Nodo):
    """``APAGAR <identificador>``."""

    identificador: str
    line: int = 1
    column: int = 1

    @property
    def device_id(self) -> str:
        return self.identificador


@dataclass(frozen=True, slots=True)
class Activar(Nodo):
    """``ACTIVAR <identificador>``."""

    identificador: str
    line: int = 1
    column: int = 1

    @property
    def device_id(self) -> str:
        return self.identificador


@dataclass(frozen=True, slots=True)
class Desactivar(Nodo):
    """``DESACTIVAR <identificador>``."""

    identificador: str
    line: int = 1
    column: int = 1

    @property
    def device_id(self) -> str:
        return self.identificador


@dataclass(frozen=True, slots=True)
class Consultar(Nodo):
    """``CONSULTAR <identificador>``."""

    identificador: str
    line: int = 1
    column: int = 1

    @property
    def device_id(self) -> str:
        return self.identificador


@dataclass(frozen=True, slots=True)
class Listar(Nodo):
    """``LISTAR DISPOSITIVOS``."""

    line: int = 1
    column: int = 1


@dataclass(frozen=True, slots=True)
class Notificar(Nodo):
    """``NOTIFICAR <cadena>``."""

    mensaje: str
    line: int = 1
    column: int = 1


@dataclass(frozen=True, slots=True)
class EnviarCorreo(Nodo):
    """``ENVIAR CORREO A <cadena> MENSAJE <cadena>``."""

    destinatario: str
    mensaje: str
    line: int = 1
    column: int = 1

    @property
    def recipient(self) -> str:
        return self.destinatario


@dataclass(frozen=True, slots=True)
class ComparacionEstado(Nodo):
    """Condición ``<identificador> == <estado>`` de un condicional."""

    identificador: str
    operador: str
    estado: str
    line: int = 1
    column: int = 1

    @property
    def device_id(self) -> str:
        return self.identificador

    @property
    def operator(self) -> str:
        return self.operador

    @property
    def expected_state(self) -> str:
        return self.estado


@dataclass(frozen=True, slots=True)
class Condicional(Nodo):
    """``SI <identificador> == <estado> ENTONCES <instrucción>``."""

    condicion: ComparacionEstado
    instruccion: Nodo
    line: int = 1
    column: int = 1

    @property
    def condition(self) -> ComparacionEstado:
        return self.condicion

    @property
    def then_instruction(self) -> Nodo:
        return self.instruccion

    @property
    def entonces(self) -> Nodo:
        return self.instruccion

    @property
    def identificador(self) -> str:
        return self.condicion.identificador

    @property
    def operador(self) -> str:
        return self.condicion.operador

    @property
    def estado(self) -> str:
        return self.condicion.estado

    @property
    def device_id(self) -> str:
        return self.condicion.identificador

    @property
    def operator(self) -> str:
        return self.condicion.operador

    @property
    def expected_state(self) -> str:
        return self.condicion.estado


@dataclass(frozen=True, slots=True)
class CreateDevice(Nodo):
    """``CREAR DISPOSITIVO <id> TIPO <tipo> NOMBRE <cadena> [UBICACION <cadena>]``."""

    identificador: str
    tipo: str
    nombre: str
    ubicacion: str | None = None
    line: int = 1
    column: int = 1

    @property
    def id(self) -> str:
        return self.identificador

    @property
    def type(self) -> str:
        return self.tipo

    @property
    def name(self) -> str:
        return self.nombre

    @property
    def location(self) -> str | None:
        return self.ubicacion


@dataclass(frozen=True, slots=True)
class UpdateDevice(Nodo):
    """``ACTUALIZAR DISPOSITIVO <id> <campo> <cadena>``."""

    identificador: str
    campo: str
    valor: str
    line: int = 1
    column: int = 1

    @property
    def id(self) -> str:
        return self.identificador

    @property
    def field(self) -> str:
        return self.campo

    @property
    def value(self) -> str:
        return self.valor


@dataclass(frozen=True, slots=True)
class DeleteDevice(Nodo):
    """``ELIMINAR DISPOSITIVO <id>``."""

    identificador: str
    line: int = 1
    column: int = 1

    @property
    def id(self) -> str:
        return self.identificador


@dataclass(frozen=True, slots=True)
class ConfigureClimate(Nodo):
    """``CONFIGURAR <id> TEMPERATURA <entero> | MODO <modo>``."""

    identificador: str
    propiedad: str
    valor: int | str
    line: int = 1
    column: int = 1

    @property
    def id(self) -> str:
        return self.identificador

    @property
    def value(self) -> int | str:
        return self.valor

    @property
    def property(self) -> str:
        return self.propiedad


#: Unión de todas las instrucciones que puede contener un programa.
Instruccion = (
    Encender
    | Apagar
    | Activar
    | Desactivar
    | Consultar
    | Listar
    | Notificar
    | EnviarCorreo
    | Condicional
    | CreateDevice
    | UpdateDevice
    | DeleteDevice
    | ConfigureClimate
)
