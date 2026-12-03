"""Análisis semántico: tabla de símbolos y validaciones.

Verifica que los comandos tengan sentido en el contexto de la aplicación:
el dispositivo existe y la operación es compatible con su tipo. Por
ejemplo, `ENCENDER dispositivo99` es un error semántico y `ENCENDER
alarma1` es una operación incompatible.

API pública::

    from app.semantico import validar, validar_texto, SemanticError

    validar_texto("ENCENDER led1")       # texto: lexer + parser + semántica
    validar(parse_text("ENCENDER led1")) # AST ya construido

Ambas funciones lanzan :class:`SemanticError` con el formato del contrato de
API (``stage``, ``line``, ``column``, ``code``, ``message``) en el primer
error.  La tabla de símbolos inicial se reproduce con
:func:`app.semantico.tabla.tabla_inicial`.
"""

from app.semantico.analizador import (
    CAMPOS_ACTUALIZABLES,
    MODOS_CLIMA_VALIDOS,
    SEM_DEVICE_NOT_FOUND,
    SEM_DEVICE_REQUIRED,
    SEM_DUPLICATE_DEVICE,
    SEM_INVALID_CLIMATE_MODE,
    SEM_INVALID_TEMPERATURE,
    SEM_OPERATION_NOT_ALLOWED,
    SEM_PROTECTED_FIELD,
    SEM_STATE_TYPE_MISMATCH,
    STAGE_SEMANTIC,
    AnalizadorSemantico,
    SemanticError,
    validar,
    validar_texto,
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
    tabla_desde_dicts,
    tabla_inicial,
)

__all__ = [
    "AnalizadorSemantico",
    "CAMPOS_ACTUALIZABLES",
    "CONFIGURACION_CLIMA_INICIAL",
    "Dispositivo",
    "ESTADOS_POR_TIPO",
    "ESTADO_INICIAL_POR_TIPO",
    "MODOS_CLIMA_VALIDOS",
    "OPERACIONES_POR_TIPO",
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
    "TEMPERATURA_MAX",
    "TEMPERATURA_MIN",
    "TablaSimbolos",
    "tabla_desde_dicts",
    "tabla_inicial",
    "validar",
    "validar_texto",
]
