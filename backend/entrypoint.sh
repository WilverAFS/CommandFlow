#!/bin/sh
# Entrypoint del backend en Docker (issue #10).
#
# Sin este paso, en una base de datos vacía el backend arrancaba sin tablas:
# el lifespan de app.main fallaba al hacer el seed, la persistencia quedaba
# desactivada (persistencia.guardado == false) y el historial devolvía 500.
# Por eso aquí, antes de arrancar uvicorn:
#   1. se espera a PostgreSQL,
#   2. se aplican las migraciones (alembic upgrade head),
#   3. se ejecuta el seed idempotente (python -m app.db.seed).
#
# Si la migración o el seed fallan, el contenedor termina con error en lugar
# de arrancar un backend sin base de datos.
set -e

# 1. Esperar a PostgreSQL (por si el healthcheck de Compose no bastara).
python - <<'PY'
import os
import socket
import sys
import time
from urllib.parse import urlparse

url = urlparse(os.environ.get(
    "DATABASE_URL",
    "postgresql+psycopg2://commandflow:commandflow@postgres:5432/commandflow",
))
host = url.hostname or "postgres"
port = url.port or 5432

for intento in range(1, 31):
    try:
        with socket.create_connection((host, port), timeout=2):
            print(f"PostgreSQL disponible en {host}:{port} (intento {intento}).", flush=True)
            break
    except OSError:
        print(f"Esperando a PostgreSQL en {host}:{port}... (intento {intento}/30)", flush=True)
        time.sleep(1)
else:
    print("No se pudo conectar a PostgreSQL tras 30 intentos.", flush=True)
    sys.exit(1)
PY

# 2. Migraciones.
alembic upgrade head

# 3. Seed idempotente (4 tipos + 5 dispositivos iniciales).
python -m app.db.seed

# 4. API.
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
