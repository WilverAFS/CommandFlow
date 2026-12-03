#!/bin/sh
# Verificación del stack de CommandFlow con Docker (issue #10).
#
# Levanta los 4 servicios, comprueba que responden y verifica que un correo
# enviado desde la API aparece en la bandeja de Mailpit.
#
# Uso:
#   sh scripts/verificar_docker.sh
#
# Requisitos: docker compose, curl y python3. No deja servicios corriendo
# al final salvo que se pase --dejar-levantado.
#
# Salida: una línea PASS/FAIL por comprobación y código de salida 0 solo
# si todas pasan. Para parar manualmente: docker compose down -v

DEJAR_LEVANTADO=0
if [ "$1" = "--dejar-levantado" ]; then
  DEJAR_LEVANTADO=1
fi

FALLOS=0

# La contraseña de PostgreSQL vive en .env (ver .env.example).
if [ ! -f .env ]; then
  echo "Falta el archivo .env: copia .env.example como .env y pon una contraseña en POSTGRES_PASSWORD." >&2
  exit 1
fi

comprobar() {
  # comprobar <nombre> <comando...>
  nombre="$1"
  shift
  if "$@" >/dev/null 2>&1; then
    echo "PASS: $nombre"
  else
    echo "FAIL: $nombre"
    FALLOS=$((FALLOS + 1))
  fi
}

echo "== Levantando el stack =="
docker compose up --build -d || exit 1

echo "== Esperando a que el backend responda (máx. 90 s) =="
i=0
until curl -fsS http://localhost:8000/health >/dev/null 2>&1; do
  i=$((i + 1))
  if [ "$i" -ge 90 ]; then
    echo "FAIL: el backend no respondió a /health en 90 s"
    docker compose ps
    docker compose logs --tail=50 backend
    exit 1
  fi
  sleep 1
done
echo "PASS: backend responde a /health"

comprobar "frontend sirve en http://localhost:5173" \
  curl -fsS http://localhost:5173/
comprobar "API responde en http://localhost:8000/docs" \
  curl -fsS http://localhost:8000/docs
comprobar "API health con base de datos (database: up)" \
  sh -c "curl -fsS http://localhost:8000/api/v1/health | grep -q '\"database\": *\"up\"'"
comprobar "GET /api/v1/dispositivos devuelve los 5 dispositivos" \
  sh -c "curl -fsS http://localhost:8000/api/v1/dispositivos | grep -q 'led1' && curl -fsS http://localhost:8000/api/v1/dispositivos | grep -q 'clima1'"
comprobar "Mailpit responde en http://localhost:8025" \
  curl -fsS http://localhost:8025/api/v1/info

echo "== Correo de prueba =="
DESTINATARIO="prueba-docker@ejemplo.com"
curl -fsS -X POST http://localhost:8000/api/v1/ejecutar \
  -H 'Content-Type: application/json' \
  -d "{\"texto\": \"ENVIAR CORREO A \\\"$DESTINATARIO\\\" MENSAJE \\\"Prueba Docker\\\"\"}" \
  | grep -q '"estado": *"COMPLETADA"' \
  && echo "PASS: ENVIAR CORREO se ejecutó (COMPLETADA)" \
  || { echo "FAIL: ENVIAR CORREO no se completó"; FALLOS=$((FALLOS + 1)); }

# Mailpit tarda un instante en indexar el mensaje.
i=0
while [ "$i" -lt 10 ]; do
  if curl -fsS "http://localhost:8025/api/v1/messages" | grep -q "$DESTINATARIO"; then
    break
  fi
  sleep 1
  i=$((i + 1))
done
comprobar "el correo aparece en la bandeja de Mailpit (http://localhost:8025)" \
  sh -c "curl -fsS 'http://localhost:8025/api/v1/messages' | grep -q '$DESTINATARIO'"

echo "== Estado de los servicios =="
docker compose ps

if [ "$DEJAR_LEVANTADO" -eq 0 ]; then
  echo "== Parando el stack =="
  docker compose down -v
fi

if [ "$FALLOS" -gt 0 ]; then
  echo "RESULTADO: $FALLOS comprobación(es) fallaron."
  exit 1
fi
echo "RESULTADO: todas las comprobaciones pasaron."
