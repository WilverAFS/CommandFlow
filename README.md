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

## Desarrollo sin Docker

Backend:

```bash
cd backend
pip install -r requirements.txt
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

- Wilver Alofredo Flores Santiago: Motor del lenguaje, gestion del proyecto y documentacion.
- Diego Pacheco Cruz: Ejecución, API, frontend y Docker
