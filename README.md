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
respaldan están en `backend/tests/test_integracion.py`:

```bash
cd backend
pytest tests/
```

## Desarrollo sin Docker

Backend:

```bash
cd backend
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
    main.py          # FastAPI: salud, dispositivos, ejecutar
    dispositivos.py  # Tabla de símbolos inicial (dispositivos simulados)
    lexer/           # Analizador léxico
    parser/          # Analizador sintáctico + AST
    semantico/       # Tabla de símbolos y validaciones semánticas
    ir/              # Generador de código intermedio + optimizador
    ejecutor/        # Máquina virtual
  tests/             # Pytest
frontend/
  src/
    components/      # Consola, panel de dispositivos, historial
    services/        # Cliente de la API
docs/
  gramatica.md       # Gramática EBNF, tokens, IR y casos de prueba
```

## Ramas

- `main`: estable, solo se fusiona desde `develop`.
- `develop`: integración.
- `feature/lexer`, `feature/parser`, `feature/semantic`, `feature/executor`,
  `feature/frontend`, `feature/docker`.

## Equipo

Wilver Flores (motor del lenguaje) y Diego Pacheco (ejecución, API, frontend,
Docker). Entrega máxima: jueves 3 de diciembre de 2026.
