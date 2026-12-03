"""Analizador semántico de CommandFlow.

Recibe el AST del parser y valida cada instrucción contra la tabla de
símbolos antes de que el ejecutor la procese.  No accede a la base de datos:
trabaja sobre una copia de la tabla de dominio, que evoluciona dentro del
programa para que un ``CREAR`` o un ``ELIMINAR`` afecten a las instrucciones
siguientes.

Uso::

    from app.semantico import validar_texto

    validar_texto("ENCENDER led1")  # devuelve None si es válido

Si la validación falla se lanza :class:`SemanticError` con el formato del
contrato de API y la validación se detiene en el primer error.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace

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
from app.semantico.tabla import (
    CONFIGURACION_CLIMA_INICIAL,
    ESTADOS_POR_TIPO,
    ESTADO_INICIAL_POR_TIPO,
    OPERACIONES_POR_TIPO,
    TEMPERATURA_MAX,
    TEMPERATURA_MIN,
    Dispositivo,
    TablaSimbolos,
    tabla_inicial,
)

#: Etapa del contrato de API para los errores semánticos.
STAGE_SEMANTIC = "SEMANTIC"

#: El identificador no existe o no está activo.
SEM_DEVICE_NOT_FOUND = "SEM_DEVICE_NOT_FOUND"
#: El identificador de un dispositivo nuevo ya está registrado.
SEM_DUPLICATE_DEVICE = "SEM_DUPLICATE_DEVICE"
#: La operación no es compatible con el tipo del dispositivo.
SEM_OPERATION_NOT_ALLOWED = "SEM_OPERATION_NOT_ALLOWED"
#: El estado comparado no pertenece al tipo del dispositivo.
SEM_STATE_TYPE_MISMATCH = "SEM_STATE_TYPE_MISMATCH"
#: La temperatura objetivo está fuera del rango 16-30 °C.
SEM_INVALID_TEMPERATURE = "SEM_INVALID_TEMPERATURE"
#: El modo no pertenece al catálogo de CLIMA.
SEM_INVALID_CLIMATE_MODE = "SEM_INVALID_CLIMATE_MODE"
#: Se intenta actualizar o eliminar un dispositivo inexistente/inactivo.
SEM_DEVICE_REQUIRED = "SEM_DEVICE_REQUIRED"
#: El CRUD por comandos intenta modificar un campo protegido.
SEM_PROTECTED_FIELD = "SEM_PROTECTED_FIELD"

#: Modos válidos de la producción ``modo_clima``.
MODOS_CLIMA_VALIDOS: frozenset[str] = frozenset(
    {"FRIO", "VENTILACION", "AUTOMATICO"}
)

#: Campos que ``ACTUALIZAR DISPOSITIVO`` puede modificar.
CAMPOS_ACTUALIZABLES: frozenset[str] = frozenset({"NOMBRE", "UBICACION"})

#: Operación asociada a cada nodo de control.
_OPERACIONES: tuple[tuple[type[Nodo], str], ...] = (
    (Encender, "ENCENDER"),
    (Apagar, "APAGAR"),
    (Activar, "ACTIVAR"),
    (Desactivar, "DESACTIVAR"),
)


class SemanticError(Exception):
    """Error semántico con el formato del contrato de API."""

    def __init__(
        self,
        code: str,
        message: str,
        line: int,
        column: int,
        stage: str = STAGE_SEMANTIC,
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


class AnalizadorSemantico:
    """Valida un AST contra la tabla de símbolos de CommandFlow."""

    def __init__(self, tabla: TablaSimbolos | None = None):
        base = tabla.copiar() if tabla is not None else tabla_inicial()
        self._tabla_base = base
        self._tabla = base.copiar()

    @property
    def tabla(self) -> TablaSimbolos:
        """Copia de trabajo usada por la última validación."""
        return self._tabla

    # -- API pública -----------------------------------------------------

    def validar(self, programa: Programa | Nodo) -> None:
        """Valida ``programa`` y detiene en el primer error semántico.

        Acepta un nodo :class:`Programa` o una instrucción suelta.  La tabla
        de trabajo parte siempre de la tabla base para que una validación no
        contamine a la siguiente.
        """
        self._tabla = self._tabla_base.copiar()

        if isinstance(programa, Programa):
            instrucciones: Sequence[Nodo] = programa.instrucciones
        else:
            instrucciones = (programa,)

        for instruccion in instrucciones:
            self._validar_instruccion(instruccion)

    # -- Despacho por tipo de nodo --------------------------------------

    def _validar_instruccion(self, nodo: Nodo) -> None:
        if isinstance(nodo, CreateDevice):
            self._validar_crear(nodo)
        elif isinstance(nodo, UpdateDevice):
            self._validar_actualizar(nodo)
        elif isinstance(nodo, DeleteDevice):
            self._validar_eliminar(nodo)
        elif isinstance(nodo, ConfigureClimate):
            self._validar_configurar(nodo)
        elif isinstance(nodo, Condicional):
            self._validar_condicional(nodo)
        elif isinstance(nodo, Consultar):
            self._requerir_activo(nodo.identificador, nodo)
        elif isinstance(nodo, Listar):
            return
        elif isinstance(nodo, (Notificar, EnviarCorreo)):
            return
        else:
            for clase, operacion in _OPERACIONES:
                if isinstance(nodo, clase):
                    self._validar_control(
                        nodo.identificador, operacion, nodo
                    )
                    return

    # -- Reglas ----------------------------------------------------------

    def _validar_control(
        self, identificador: str, operacion: str, nodo: Nodo
    ) -> None:
        dispositivo = self._requerir_activo(identificador, nodo)
        permitidas = OPERACIONES_POR_TIPO.get(dispositivo.tipo, ())
        if operacion not in permitidas:
            raise self._error(
                SEM_OPERATION_NOT_ALLOWED,
                f"La operación {operacion} no está permitida para el "
                f"dispositivo '{identificador}' de tipo {dispositivo.tipo}",
                nodo,
            )

    def _validar_condicional(self, nodo: Condicional) -> None:
        condicion = nodo.condicion
        dispositivo = self._requerir_activo(
            condicion.identificador, condicion
        )
        estados = ESTADOS_POR_TIPO.get(dispositivo.tipo, frozenset())
        if condicion.estado not in estados:
            raise self._error(
                SEM_STATE_TYPE_MISMATCH,
                f"El estado {condicion.estado} no corresponde al tipo "
                f"{dispositivo.tipo} del dispositivo "
                f"'{condicion.identificador}'",
                condicion,
            )
        self._validar_instruccion(nodo.instruccion)

    def _validar_crear(self, nodo: CreateDevice) -> None:
        if self._tabla.existe(nodo.identificador):
            raise self._error(
                SEM_DUPLICATE_DEVICE,
                f"El dispositivo '{nodo.identificador}' ya existe",
                nodo,
            )

        configuracion = (
            dict(CONFIGURACION_CLIMA_INICIAL)
            if nodo.tipo == "CLIMA"
            else {}
        )
        self._tabla.agregar(
            Dispositivo(
                identificador=nodo.identificador,
                tipo=nodo.tipo,
                estado=ESTADO_INICIAL_POR_TIPO.get(nodo.tipo, "APAGADO"),
                ubicacion=nodo.ubicacion,
                configuracion=configuracion,
                operaciones=OPERACIONES_POR_TIPO.get(nodo.tipo, ()),
                activo=True,
                nombre=nodo.nombre,
            )
        )

    def _validar_actualizar(self, nodo: UpdateDevice) -> None:
        self._requerir_para_crud(nodo.identificador, nodo)
        if nodo.campo not in CAMPOS_ACTUALIZABLES:
            raise self._error(
                SEM_PROTECTED_FIELD,
                f"No se puede modificar el campo '{nodo.campo}'; solo "
                "NOMBRE y UBICACION son actualizables",
                nodo,
            )

        dispositivo = self._tabla.obtener(nodo.identificador)
        assert dispositivo is not None  # garantizado por _requerir_para_crud
        if nodo.campo == "NOMBRE":
            actualizado = _reemplazar(dispositivo, nombre=nodo.valor)
        else:
            actualizado = _reemplazar(dispositivo, ubicacion=nodo.valor)
        self._tabla.reemplazar(actualizado)

    def _validar_eliminar(self, nodo: DeleteDevice) -> None:
        self._requerir_para_crud(nodo.identificador, nodo)
        self._tabla.marcar_inactivo(nodo.identificador)

    def _validar_configurar(self, nodo: ConfigureClimate) -> None:
        dispositivo = self._requerir_activo(nodo.identificador, nodo)
        if dispositivo.tipo != "CLIMA":
            raise self._error(
                SEM_OPERATION_NOT_ALLOWED,
                "La operación CONFIGURAR solo está permitida para "
                f"dispositivos CLIMA; '{nodo.identificador}' es "
                f"{dispositivo.tipo}",
                nodo,
            )

        if nodo.propiedad == "TEMPERATURA":
            if (
                not isinstance(nodo.valor, int)
                or isinstance(nodo.valor, bool)
                or not TEMPERATURA_MIN <= nodo.valor <= TEMPERATURA_MAX
            ):
                raise self._error(
                    SEM_INVALID_TEMPERATURE,
                    f"La temperatura debe estar entre {TEMPERATURA_MIN} y "
                    f"{TEMPERATURA_MAX} °C; se recibió {nodo.valor!r}",
                    nodo,
                )
            valor = nodo.valor
            clave = "temperatura"
        elif nodo.propiedad == "MODO":
            if nodo.valor not in MODOS_CLIMA_VALIDOS:
                raise self._error(
                    SEM_INVALID_CLIMATE_MODE,
                    f"El modo {nodo.valor!r} no pertenece al catálogo de "
                    "CLIMA (FRIO, VENTILACION, AUTOMATICO)",
                    nodo,
                )
            valor = nodo.valor
            clave = "modo"
        else:
            raise self._error(
                SEM_OPERATION_NOT_ALLOWED,
                f"La propiedad '{nodo.propiedad}' no se puede configurar",
                nodo,
            )

        assert dispositivo is not None
        configuracion = {**dispositivo.configuracion, clave: valor}
        self._tabla.reemplazar(
            _reemplazar(dispositivo, configuracion=configuracion)
        )

    # -- Utilidades ------------------------------------------------------

    def _requerir_activo(
        self, identificador: str, nodo: Nodo
    ) -> Dispositivo:
        dispositivo = self._tabla.obtener(identificador)
        if dispositivo is None or not dispositivo.activo:
            raise self._error(
                SEM_DEVICE_NOT_FOUND,
                f"El dispositivo '{identificador}' no existe o no está "
                "activo",
                nodo,
            )
        return dispositivo

    def _requerir_para_crud(
        self, identificador: str, nodo: Nodo
    ) -> Dispositivo:
        dispositivo = self._tabla.obtener(identificador)
        if dispositivo is None or not dispositivo.activo:
            raise self._error(
                SEM_DEVICE_REQUIRED,
                f"El dispositivo '{identificador}' debe existir y estar "
                "activo para actualizarlo o eliminarlo",
                nodo,
            )
        return dispositivo

    def _error(self, code: str, message: str, nodo: Nodo) -> SemanticError:
        return SemanticError(
            code=code,
            message=message,
            line=nodo.line,
            column=nodo.column,
        )


def _reemplazar(dispositivo: Dispositivo, **cambios: object) -> Dispositivo:
    """Devuelve una copia del dispositivo con los campos indicados."""
    return replace(dispositivo, **cambios)


def validar(
    programa: Programa | Nodo, tabla: TablaSimbolos | None = None
) -> None:
    """Valida un programa (o una instrucción) contra la tabla de símbolos.

    Lanza :class:`SemanticError` en el primer error.  La tabla recibida no
    se modifica: el analizador trabaja sobre una copia.
    """
    AnalizadorSemantico(tabla).validar(programa)


def validar_texto(
    texto: str, tabla: TablaSimbolos | None = None
) -> None:
    """Ejecuta lexer, parser y análisis semántico sobre ``texto``.

    Los errores léxicos (:class:`LexerError`) y sintácticos
    (:class:`ParserError`) se propagan sin llegar al análisis semántico.
    """
    programa = parse_text(texto)
    validar(programa, tabla)


__all__ = [
    "AnalizadorSemantico",
    "CAMPOS_ACTUALIZABLES",
    "MODOS_CLIMA_VALIDOS",
    "SEM_DEVICE_NOT_FOUND",
    "SEM_DEVICE_REQUIRED",
    "SEM_DUPLICATE_DEVICE",
    "SEM_INVALID_CLIMATE_MODE",
    "SEM_INVALID_TEMPERATURE",
    "SEM_OPERATION_NOT_ALLOWED",
    "SEM_PROTECTED_FIELD",
    "SEM_STATE_TYPE_MISMATCH",
    "STAGE_SEMANTIC",
    "SemanticError",
    "validar",
    "validar_texto",
]
