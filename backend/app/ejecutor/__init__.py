"""Motor de ejecución: máquina virtual propia.

Traduce las instrucciones intermedias a operaciones ejecutables: identifica
la operación, obtiene el dispositivo, valida el estado solicitado,
actualiza el estado, guarda el resultado y notifica a la interfaz. Para
SEND_EMAIL solicita la operación al servicio de correo configurado
(Mailpit).
"""

from app.ejecutor.motor import MotorIR

__all__ = ["MotorIR"]
