"""Seed base de CommandFlow.

Carga el catálogo de tipos y los 5 dispositivos de la Tabla 8 del documento.
Idempotente: se puede ejecutar varias veces sin duplicar nada.

Uso:
    python -m app.db.seed
"""

from app.db.database import SessionLocal
from app.db.models import Dispositivo, TipoDispositivo

TIPOS = [
    {
        "nombre": "LED",
        "descripcion": "Diodo emisor de luz",
        "estados_admitidos": ["ENCENDIDO", "APAGADO"],
    },
    {
        "nombre": "ALARMA",
        "descripcion": "Alarma de acceso",
        "estados_admitidos": ["ACTIVADA", "DESACTIVADA"],
    },
    {
        "nombre": "VENTILADOR",
        "descripcion": "Ventilador",
        "estados_admitidos": ["ENCENDIDO", "APAGADO"],
    },
    {
        "nombre": "CLIMA",
        "descripcion": "Aire acondicionado",
        "estados_admitidos": ["ENCENDIDO", "APAGADO"],
    },
]

# El nombre inicial es el propio identificador; el usuario lo cambia con
# ACTUALIZAR DISPOSITIVO. La ubicación de clima1 no está en la Tabla 8,
# por eso queda en NULL.
DISPOSITIVOS = [
    {
        "identificador": "led1",
        "tipo": "LED",
        "nombre": "led1",
        "ubicacion": "sala",
        "estado": "APAGADO",
        "configuracion": {},
    },
    {
        "identificador": "led2",
        "tipo": "LED",
        "nombre": "led2",
        "ubicacion": "cocina",
        "estado": "ENCENDIDO",
        "configuracion": {},
    },
    {
        "identificador": "alarma1",
        "tipo": "ALARMA",
        "nombre": "alarma1",
        "ubicacion": "acceso",
        "estado": "ACTIVADA",
        "configuracion": {},
    },
    {
        "identificador": "ventilador1",
        "tipo": "VENTILADOR",
        "nombre": "ventilador1",
        "ubicacion": "estudio",
        "estado": "APAGADO",
        "configuracion": {},
    },
    {
        "identificador": "clima1",
        "tipo": "CLIMA",
        "nombre": "clima1",
        "ubicacion": None,
        "estado": "APAGADO",
        "configuracion": {"temperatura": 24, "modo": "AUTOMATICO"},
    },
]


def seed_db() -> dict:
    """Inserta los tipos y dispositivos que falten. Devuelve lo insertado."""
    insertados = {"tipos": 0, "dispositivos": 0}
    with SessionLocal() as db:
        tipos = {}
        for tipo in TIPOS:
            fila = (
                db.query(TipoDispositivo)
                .filter_by(nombre=tipo["nombre"])
                .one_or_none()
            )
            if fila is None:
                fila = TipoDispositivo(**tipo)
                db.add(fila)
                db.flush()
                insertados["tipos"] += 1
            tipos[tipo["nombre"]] = fila

        for dispositivo in DISPOSITIVOS:
            existe = (
                db.query(Dispositivo)
                .filter_by(identificador=dispositivo["identificador"])
                .one_or_none()
            )
            if existe is None:
                db.add(
                    Dispositivo(
                        tipo_id=tipos[dispositivo["tipo"]].id,
                        identificador=dispositivo["identificador"],
                        nombre=dispositivo["nombre"],
                        ubicacion=dispositivo["ubicacion"],
                        estado=dispositivo["estado"],
                        configuracion=dispositivo["configuracion"],
                    )
                )
                insertados["dispositivos"] += 1

        db.commit()
    return insertados


if __name__ == "__main__":
    resultado = seed_db()
    print(
        f"Seed listo: {resultado['tipos']} tipos y "
        f"{resultado['dispositivos']} dispositivos insertados."
    )
