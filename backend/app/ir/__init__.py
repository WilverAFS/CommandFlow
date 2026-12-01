"""Código intermedio (IR) y optimización.

Genera la representación intermedia (GET_STATE, SET_STATE, COMPARE,
JUMP_IF_FALSE, NOTIFY, SEND_EMAIL, HALT) y aplica las dos optimizaciones:
eliminar instrucciones redundantes y eliminar asignaciones sobrescritas.
Las operaciones con efectos externos (SEND_EMAIL) nunca se eliminan ni se
reordenan.
"""
