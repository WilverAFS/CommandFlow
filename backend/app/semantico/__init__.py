"""Análisis semántico: tabla de símbolos y validaciones.

Verifica que los comandos tengan sentido en el contexto de la aplicación:
el dispositivo existe y la operación es compatible con su tipo. Por
ejemplo, `ENCENDER dispositivo99` es un error semántico y `ENCENDER
alarma1` es una operación incompatible.
"""
