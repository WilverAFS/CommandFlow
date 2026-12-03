"""Tabla de símbolos de CommandFlow.

Representación de dominio independiente del esquema físico.  No accede a la
base de datos: la API se encarga de cargar/guardar la persistencia (issue #8).

La tabla inicial reproduce la Tabla 8 del documento y los datos del seed:
led1, led2, alarma1, ventilador1 y clima1.  Cada ejecución del analizador
trabaja sobre una copia para que los cambios de un programa no afecten a los
siguientes.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field, replace

#: Operaciones permitidas por tipo (Tabla 9 y Tabla 8 del documento).
OPERACIONES_POR_TIPO: dict[str, tuple[str, ...]] = {
    "LED": ("ENCENDER", "APAGAR", "CONSULTAR"),
    "ALARMA": ("ACTIVAR", "DESACTIVAR", "CONSULTAR"),
    "VENTILADOR": ("ENCENDER", "APAGAR", "CONSULTAR"),
    "CLIMA": ("ENCENDER", "APAGAR", "CONSULTAR", "CONFIGURAR"),
}

#: Estados válidos para cada tipo de dispositivo.
ESTADOS_POR_TIPO: dict[str, frozenset[str]] = {
    "LED": frozenset({"ENCENDIDO", "APAGADO"}),
    "ALARMA": frozenset({"ACTIVADA", "DESACTIVADA"}),
    "VENTILADOR": frozenset({"ENCENDIDO", "APAGADO"}),
    "CLIMA": frozenset({"ENCENDIDO", "APAGADO"}),
}

#: Estado inicial de un dispositivo recién creado, según su tipo.
ESTADO_INICIAL_POR_TIPO: dict[str, str] = {
    "LED": "APAGADO",
    "ALARMA": "DESACTIVADA",
    "VENTILADOR": "APAGADO",
    "CLIMA": "APAGADO",
}

#: Rango permitido para la temperatura objetivo de un CLIMA.
TEMPERATURA_MIN = 16
TEMPERATURA_MAX = 30

#: Configuración inicial de un CLIMA recién creado.
CONFIGURACION_CLIMA_INICIAL: dict[str, object] = {
    "temperatura": 24,
    "modo": "AUTOMATICO",
}


@dataclass(frozen=True, slots=True)
class Dispositivo:
    """Entrada de la tabla de símbolos para un dispositivo."""

    identificador: str
    tipo: str
    estado: str
    ubicacion: str | None = None
    configuracion: dict[str, object] = field(default_factory=dict)
    operaciones: tuple[str, ...] = ()
    activo: bool = True
    nombre: str | None = None

    @property
    def id(self) -> str:
        return self.identificador

    @property
    def type(self) -> str:
        return self.tipo

    @property
    def name(self) -> str | None:
        return self.nombre

    @property
    def location(self) -> str | None:
        return self.ubicacion

    @property
    def operations(self) -> tuple[str, ...]:
        return self.operaciones


class TablaSimbolos:
    """Tabla mutable de dispositivos indexada por identificador."""

    def __init__(self, dispositivos: Iterable[Dispositivo] = ()):
        self._dispositivos: dict[str, Dispositivo] = {
            dispositivo.identificador: dispositivo for dispositivo in dispositivos
        }

    def copiar(self) -> "TablaSimbolos":
        """Devuelve una copia independiente de la tabla."""
        return TablaSimbolos(self._dispositivos.values())

    def obtener(self, identificador: str) -> Dispositivo | None:
        """Devuelve la entrada, incluso si está inactiva, o ``None``."""
        return self._dispositivos.get(identificador)

    def existe(self, identificador: str) -> bool:
        """Indica si el identificador está registrado (activo o inactivo)."""
        return identificador in self._dispositivos

    def esta_activo(self, identificador: str) -> bool:
        """Indica si el dispositivo existe y está activo."""
        dispositivo = self.obtener(identificador)
        return dispositivo is not None and dispositivo.activo

    def agregar(self, dispositivo: Dispositivo) -> None:
        """Registra un dispositivo nuevo."""
        if self.existe(dispositivo.identificador):
            raise ValueError(
                f"El dispositivo '{dispositivo.identificador}' ya existe"
            )
        self._dispositivos[dispositivo.identificador] = dispositivo

    def reemplazar(self, dispositivo: Dispositivo) -> None:
        """Reemplaza la entrada de un dispositivo existente."""
        if not self.existe(dispositivo.identificador):
            raise KeyError(
                f"El dispositivo '{dispositivo.identificador}' no existe"
            )
        self._dispositivos[dispositivo.identificador] = dispositivo

    def marcar_inactivo(self, identificador: str) -> Dispositivo:
        """Aplica eliminación lógica y devuelve la entrada resultante."""
        dispositivo = self.obtener(identificador)
        if dispositivo is None:
            raise KeyError(f"El dispositivo '{identificador}' no existe")
        eliminado = replace(dispositivo, activo=False)
        self._dispositivos[identificador] = eliminado
        return eliminado

    @property
    def dispositivos(self) -> tuple[Dispositivo, ...]:
        """Entradas de la tabla en orden de inserción."""
        return tuple(self._dispositivos.values())

    @property
    def identificadores(self) -> tuple[str, ...]:
        return tuple(self._dispositivos)

    def __contains__(self, identificador: object) -> bool:
        return identificador in self._dispositivos

    def __iter__(self) -> Iterator[Dispositivo]:
        return iter(self._dispositivos.values())

    def __len__(self) -> int:
        return len(self._dispositivos)


def tabla_inicial() -> TablaSimbolos:
    """Devuelve una tabla nueva con los 5 dispositivos de la Tabla 8."""
    return TablaSimbolos(
        [
            Dispositivo(
                identificador="led1",
                tipo="LED",
                estado="APAGADO",
                ubicacion="sala",
                operaciones=OPERACIONES_POR_TIPO["LED"],
                nombre="led1",
            ),
            Dispositivo(
                identificador="led2",
                tipo="LED",
                estado="ENCENDIDO",
                ubicacion="cocina",
                operaciones=OPERACIONES_POR_TIPO["LED"],
                nombre="led2",
            ),
            Dispositivo(
                identificador="alarma1",
                tipo="ALARMA",
                estado="ACTIVADA",
                ubicacion="acceso",
                operaciones=OPERACIONES_POR_TIPO["ALARMA"],
                nombre="alarma1",
            ),
            Dispositivo(
                identificador="ventilador1",
                tipo="VENTILADOR",
                estado="APAGADO",
                ubicacion="estudio",
                operaciones=OPERACIONES_POR_TIPO["VENTILADOR"],
                nombre="ventilador1",
            ),
            Dispositivo(
                identificador="clima1",
                tipo="CLIMA",
                estado="APAGADO",
                ubicacion=None,
                configuracion=dict(CONFIGURACION_CLIMA_INICIAL),
                operaciones=OPERACIONES_POR_TIPO["CLIMA"],
                nombre="clima1",
            ),
        ]
    )


def tabla_desde_dicts(dispositivos: Iterable[dict]) -> TablaSimbolos:
    """Construye una tabla a partir de los dicts de ``app.dispositivos``.

    La API valida cada programa contra el estado **actual** (issue #11):
    un dispositivo creado con ``CREAR DISPOSITIVO`` en una petición
    anterior debe existir para la siguiente (``CONSULTAR``,
    ``CONFIGURAR``...), y uno eliminado debe seguir registrado como
    inactivo para que ``ENCENDER`` tras ``ELIMINAR`` sea
    ``SEM_DEVICE_NOT_FOUND`` y un segundo ``CREAR`` sea
    ``SEM_DUPLICATE_DEVICE``.  Los campos que los dicts en memoria no
    siempre traen (``nombre``, ``ubicacion``, ``activo``) toman los
    mismos valores por defecto que la API.
    """
    entradas = []
    for d in dispositivos:
        tipo = d["tipo"]
        entradas.append(
            Dispositivo(
                identificador=d["id"],
                tipo=tipo,
                estado=d["estado"],
                ubicacion=d.get("ubicacion"),
                configuracion=dict(d.get("configuracion") or {}),
                operaciones=tuple(
                    d.get("operaciones") or OPERACIONES_POR_TIPO.get(tipo, ())
                ),
                activo=d.get("activo", True),
                nombre=d.get("nombre") or d["id"],
            )
        )
    return TablaSimbolos(entradas)


__all__ = [
    "CONFIGURACION_CLIMA_INICIAL",
    "Dispositivo",
    "ESTADOS_POR_TIPO",
    "ESTADO_INICIAL_POR_TIPO",
    "OPERACIONES_POR_TIPO",
    "TEMPERATURA_MAX",
    "TEMPERATURA_MIN",
    "TablaSimbolos",
    "tabla_desde_dicts",
    "tabla_inicial",
]
