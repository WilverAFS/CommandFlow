FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

COPY alembic.ini .

COPY alembic ./alembic

COPY entrypoint.sh .

EXPOSE 8000

# entrypoint.sh espera a PostgreSQL, aplica las migraciones de Alembic y el
# seed, y luego arranca uvicorn (issue #10). Se invoca con `sh` porque el
# archivo se sube a Git sin el bit de ejecución.
CMD ["sh", "entrypoint.sh"]
