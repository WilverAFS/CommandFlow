"""Tabla de símbolos inicial: dispositivos simulados de CommandFlow.

Refleja la tabla del documento del proyecto. El estado vive en memoria por
ahora; la persistencia en PostgreSQL llega con el backend.
"""

DISPOSITIVOS = [
    {
        "id": "led1",
        "tipo": "LED",
        "estado": "APAGADO",
        "operaciones": ["ENCENDER", "APAGAR", "CONSULTAR"],
    },
    {
        "id": "led2",
        "tipo": "LED",
        "estado": "ENCENDIDO",
        "operaciones": ["ENCENDER", "APAGAR", "CONSULTAR"],
    },
    {
        "id": "alarma1",
        "tipo": "ALARMA",
        "estado": "ACTIVADA",
        "operaciones": ["ACTIVAR", "DESACTIVAR", "CONSULTAR"],
    },
    {
        "id": "ventilador1",
        "tipo": "VENTILADOR",
        "estado": "APAGADO",
        "operaciones": ["ENCENDER", "APAGAR", "CONSULTAR"],
    },
]


def listar_dispositivos():
    """Devuelve una copia de la tabla de símbolos."""
    return [dict(d) for d in DISPOSITIVOS]
