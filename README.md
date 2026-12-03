# CommandFlow

Sistema de interpretación y ejecución de instrucciones (SmartHome).
Proyecto integrador de **Lenguajes y Autómatas II**.

El usuario escribe instrucciones en una consola web y el sistema las ejecuta
sobre dispositivos simulados:

```
ENCENDER led1
APAGAR led1
CONSULTAR led2
DESACTIVAR alarma1
SI led1 == ENCENDIDO ENTONCES APAGAR led1
ENVIAR CORREO A "usuario@ejemplo.com" MENSAJE "Hola"
CONFIGURAR clima1 TEMPERATURA 24
CREAR DISPOSITIVO clima2 TIPO CLIMA NOMBRE "Recámara"
```

Por dentro, cada instrucción pasa por: analizador léxico → analizador
sintáctico → AST → tabla de símbolos → validaciones semánticas → código
intermedio (IR) → optimización → motor de ejecución.

## Stack

| Componente | Tecnología |
|---|---|
| Frontend | React + TypeScript (Vite) |
| Backend | Python + FastAPI |
| Analizador léxico / sintáctico | Python |
| Motor de ejecución | Python (máquina virtual propia) |
| Base de datos | PostgreSQL |
| Pruebas | Pytest |
| Correo de pruebas | Mailpit |
| Contenedores | Docker + Docker Compose |

## Cómo levantar el sistema

```bash
docker compose up --build
```

- Frontend: http://localhost:5173
- Backend (API + docs): http://localhost:8000/docs
- Mailpit (bandeja de pruebas): http://localhost:8025

La aplicación debe poder ejecutarse en otra computadora siguiendo estas
instrucciones, sin pasos manuales adicionales.

En el primer arranque el backend aplica solo las migraciones de Alembic y el
seed de los 5 dispositivos (ver `backend/entrypoint.sh`), así que no hay que
correr `alembic upgrade head` ni `python -m app.db.seed` a mano.

## Verificación con Docker

```bash
sh scripts/verificar_docker.sh
```

El script levanta el stack, comprueba que responden el frontend (5173), la
API (8000, `/docs` y `/api/v1/health` con `database: up`), los 5
dispositivos en `GET /api/v1/dispositivos` y Mailpit (8025), envía un correo
de prueba con `ENVIAR CORREO` y comprueba que aparece en la bandeja de
Mailpit. Al terminar para el stack (`docker compose down -v`), salvo que se
pase `--dejar-levantado`. Ver también `docker compose ps` y
`docker compose logs backend` si algo falla.

Para parar el stack manualmente:

```bash
docker compose down -v
```

(`-v` borra el volumen `pgdata` con los datos de PostgreSQL; sin `-v` los
datos se conservan entre arranques.)

## Demostración

El guion paso a paso de la demostración final (consola, notificaciones,
correo en Mailpit, CRUD y clima, errores e historial) está en
[`docs/demo.md`](docs/demo.md). Las pruebas automatizadas que lo
respaldan están en `backend/tests/test_integracion.py`.

## Pruebas

Backend (339 pruebas en verde, Pytest):

```bash
cd backend
pytest tests/
```

| Archivo | Casos |
|---|---|
| `test_lexer.py` | 59 |
| `test_parser.py` | 50 |
| `test_semantico.py` | 88 |
| `test_ir.py` | 72 |
| `test_motor.py` | 22 |
| `test_ejecutor.py` | 10 |
| `test_api_persistencia.py` | 12 |
| `test_integracion.py` | 23 |
| `test_health.py` | 3 |

Las 23 de integración cubren las 13 pruebas funcionales obligatorias de la
consigna y los 9 escenarios ampliados de la Tabla 15 del documento
(CRUD y clima por la consola, como peticiones separadas).

Frontend (build y lint):

```bash
cd frontend
npm run build
npm run lint
```

## Variables de entorno

Backend (`backend/.env.example` → copiar como `backend/.env`):

- `DATABASE_URL`: conexión a PostgreSQL.
- `MAILPIT_HOST` (por defecto `localhost`) y `MAILPIT_PORT` (por defecto
  `1025`): servidor SMTP de pruebas. El código lee `MAILPIT_HOST` /
  `MAILPIT_PORT` (no `SMTP_HOST` / `SMTP_PORT`). En Docker Compose,
  `MAILPIT_HOST=mailpit` lo fija `docker-compose.yml`.

Frontend (`frontend/.env.example` → copiar como `frontend/.env`):

- `VITE_API_URL`: URL base de la API (por defecto
  `http://localhost:8000/api/v1`).

## Desarrollo sin Docker

Backend:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
python -m app.db.seed
uvicorn app.main:app --reload
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

## Estructura

```
backend/
  app/
    main.py          # FastAPI: salud, dispositivos, ejecutar, historial
    dispositivos.py  # Tabla de símbolos inicial (dispositivos simulados)
    lexer/           # Analizador léxico
    parser/          # Analizador sintáctico + AST
    semantico/       # Tabla de símbolos y validaciones semánticas
    ir/              # Generador de código intermedio + optimizador
    ejecutor/        # Máquina virtual
    db/              # SQLAlchemy + Alembic + seed (persistencia)
  alembic/           # Migraciones
  tests/             # Pytest (339 pruebas)
frontend/
  src/
    components/      # Consola, panel de dispositivos, historial
    pages/           # Dashboard, consola, dispositivos, historial
    services/        # Cliente de la API
    pwa.ts           # Registro del service worker
  public/
    manifest.webmanifest  # Manifiesto PWA
    sw.js            # Service worker mínimo
    favicon.svg, favicon.ico, icon-192.png, icon-512.png,
    icon-maskable-512.png, apple-touch-icon.png  # Iconos PWA
docs/
  gramatica.md       # Gramática EBNF, tokens, IR y casos de prueba
  demo.md            # Guion de la demostración final (21 pasos)
  branding.md        # Logo, colores y archivos PWA
  revision-documentacion.md  # Auditoría: documento vs código final
  evidencia-pruebas.md       # Evidencia de pruebas (para el documento)
  demostracion-final.md      # Demostración final (para el documento)
scripts/
  verificar_docker.sh  # Verificación del stack con Docker
docker-compose.yml   # frontend, backend, postgres, mailpit
```

## Ramas

- `main`: estable, solo se fusiona desde `develop`.
- `develop`: integración.
- Motor (Wilver): `feature/lexer`, `feature/parser`, `feature/semantic`.
- Ejecución, API, frontend, Docker e integración (Diego):
  `feature/executor-7`, `feature/api-8`, `feature/frontend-9`,
  `feature/docker-10`, `feature/pruebas-11`.
- PWA: `feature/frontend` (fusionada en `develop`).
- Documentación: `feature/docs` (este issue).

## Equipo

- Wilver Alofredo Flores Santiago: Motor del lenguaje, gestion del proyecto y documentacion.
- Diego Pacheco Cruz: Ejecución, API, frontend y Docker
