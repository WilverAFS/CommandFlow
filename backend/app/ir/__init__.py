"""Código intermedio (IR) y optimización.

La IR se intercambia como una lista JSON de cadenas, una instrucción por
elemento, y termina siempre en ``HALT``.  Los estados en la IR son ``ON`` y
``OFF`` (el lenguaje sigue usando ``ENCENDIDO``/``APAGADO`` y
``ACTIVADA``/``DESACTIVADA``).

Instrucciones soportadas (Tabla 11 del documento):

* ``GET_STATE``: obtiene el estado actual de un dispositivo.
* ``SET_STATE``: modifica el estado de un dispositivo.
* ``COMPARE``: compara valores y deja el resultado en un temporal.
* ``JUMP_IF_FALSE``: salta a una etiqueta si la condición es falsa.
* ``CREATE_DEVICE``: registra un dispositivo.
* ``UPDATE_DEVICE``: actualiza metadatos de un dispositivo.
* ``DELETE_DEVICE``: realiza eliminación lógica.
* ``SET_PROPERTY``: configura temperatura o modo de un clima.
* ``LIST_DEVICES``: obtiene los dispositivos activos.
* ``NOTIFY``: registra una notificación.
* ``SEND_EMAIL``: solicita el envío de un correo.
* ``HALT``: finaliza la ejecución.

API pública::

    from app.ir import generar_ir, optimizar, generar_ir_texto

    ir = generar_ir(parse_text("ENCENDER led1"))
    ir = optimizar(ir)
    ir = generar_ir_texto("ENCENDER led1")  # lexer+parser+semántica+IR

Se aplican dos optimizaciones: eliminar instrucciones redundantes y
eliminar asignaciones sobrescritas.  ``SEND_EMAIL``, ``NOTIFY``,
``CREATE_DEVICE`` y ``DELETE_DEVICE`` son barreras: nunca se eliminan ni se
reordenan.  Consulta :mod:`app.ir.optimizador` para las justificaciones.
"""

from app.ir.generador import (
    ESTADOS_OFF,
    ESTADOS_ON,
    GeneradorIR,
    compilar,
    compilar_texto,
    generar_ir,
    generar_ir_texto,
)
from app.ir.optimizador import (
    BARRERAS,
    REGLA_REDUNDANTE,
    REGLA_SOBRESCRITA,
    ResultadoOptimizacion,
    Transformacion,
    optimizar,
    optimizar_detallado,
)

__all__ = [
    "BARRERAS",
    "ESTADOS_OFF",
    "ESTADOS_ON",
    "GeneradorIR",
    "REGLA_REDUNDANTE",
    "REGLA_SOBRESCRITA",
    "ResultadoOptimizacion",
    "Transformacion",
    "compilar",
    "compilar_texto",
    "generar_ir",
    "generar_ir_texto",
    "optimizar",
    "optimizar_detallado",
]
