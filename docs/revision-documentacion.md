# Revisión de documentación — Documentacion-CommandFlow vs código final

Auditoría de consistencia del documento del proyecto contra el código
fusionado en `develop` (`057a02c`, 2 de diciembre de 2026), como parte del
issue #6 (cierre de documentación). También se auditó el contrato de API
(`ContratoAPI-CommandFlow`) contra el mismo código.

**Regla aplicada:** cuando el documento y el código discrepan, manda el
código (es el sistema entregado). Ninguna discrepancia es un error del
código: en todos los casos es el documento el que debe corregirse.

**Resultado: 25 discrepancias** (10 del núcleo del lenguaje + 15 del
sistema, de las cuales 6 son del contrato de API). Las correcciones de
este informe se aplicaron al documento real; este archivo queda como
registro de qué se corrigió y por qué.

## Núcleo del lenguaje

### N1. Tabla 6 — el ejemplo de IDENTIFICADOR no es un identificador válido

- **Sección:** "Tokens reconocidos", Tabla 6, fila IDENTIFICADOR.
- **Dice hoy:** patrón `[A-Za-z][A-Za-z0-9_]*`, ejemplo `clima_recámara1`.
- **Debe decir:** ejemplo `clima1`. El patrón es correcto; el ejemplo lo
  contradice: la `á` no es ASCII y el lexer la rechaza con
  `LEX_INVALID_CHARACTER`.
- **Evidencia:** `backend/app/lexer/lexer.py:399-408`.

### N2. Código 1 (EBNF) — el parser acepta programas y líneas vacías

- **Sección:** "Gramática formal", Código 1:
  `programa = instruccion, { SALTO_LINEA, instruccion } ;` exige al menos
  una instrucción y exactamente un salto de línea entre instrucciones.
- **Debe decir:** el parser acepta un programa vacío (devuelve un
  `Programa` sin instrucciones) e ignora las líneas vacías al inicio, al
  final y repetidas. La gramática debe documentar esa tolerancia (un
  programa vacío es sintácticamente válido, aunque la API lo rechace
  después con 422 `VALIDATION_ERROR`).
- **Evidencia:** `backend/app/parser/parser.py:109-135, 150-152`.

### N3. Código 1 (EBNF) — la producción `condicional` permite un anidamiento que el parser rechaza

- **Sección:** "Gramática formal", Código 1:
  `condicional = "SI", identificador, "==", estado, "ENTONCES", instruccion ;`.
  Leída literalmente, permite `SI ... ENTONCES SI ... ENTONCES ...`. La
  nota posterior dice que "se limita la profundidad de anidamiento a
  uno", pero la producción no expresa ese límite.
- **Debe decir:** la acción de un `SI` no puede ser otro `SI`; si
  aparece, es error sintáctico `SIN_UNEXPECTED_TOKEN`. La producción debe
  restringir la acción a una instrucción no condicional.
- **Evidencia:** `backend/app/parser/parser.py:335, 186-192`.

### N4. Tabla 7 (AST) — los nombres y los nodos no corresponden a las clases del código

- **Sección:** "Diseño del AST", Tabla 7 y Código 3.
- **Dice hoy:** nodos `Program`, `DeviceControl`, `DeviceQuery`,
  `CreateDevice`, `UpdateDevice`, `DeleteDevice`, `ConfigureClimate`,
  `Conditional` (y el texto añade `Notify` y `SendEmail`; el Código 3
  usa `ConditionalNode`, `StateComparison` y `DeviceControlNode`);
  `DeviceQuery` tiene atributos "device_id o all".
- **Debe decir:** el AST tiene 15 clases en `backend/app/parser/ast.py`:
  `Programa`, `Encender`, `Apagar`, `Activar`, `Desactivar`, `Consultar`,
  `Listar`, `Notificar`, `EnviarCorreo`, `ComparacionEstado`,
  `Condicional`, `CreateDevice`, `UpdateDevice`, `DeleteDevice`,
  `ConfigureClimate`. Faltan filas para `Listar`, `Notificar`,
  `EnviarCorreo` y `ComparacionEstado` (condición del condicional, con
  campos `identificador`, `operador`, `estado`); `DeviceControl` agrupa 4
  clases distintas y `DeviceQuery` agrupa `Consultar` y `Listar`;
  `Listar` no tiene campos y no existe ningún atributo `all`.
- **Evidencia:** `backend/app/parser/ast.py:49-292`.

### N5. Tabla 10 — dos ejemplos de error semántico son inalcanzables desde la consola

- **Sección:** "Validaciones semánticas", Tabla 10:
  `SEM_INVALID_CLIMATE_MODE` con ejemplo `CONFIGURAR clima1 MODO CALOR`;
  `SEM_PROTECTED_FIELD` con ejemplo `ACTUALIZAR … TIPO LED`.
- **Debe decir:** esas dos entradas nunca producen el código SEM
  indicado: el parser las rechaza antes del análisis semántico con
  `SIN_UNEXPECTED_TOKEN` (stage `SYNTACTIC`). `MODO` solo acepta `FRIO`,
  `VENTILACION` o `AUTOMATICO`, y `ACTUALIZAR` solo acepta `NOMBRE` o
  `UBICACION`. Los códigos existen en el analizador, pero solo se
  disparan con nodos AST construidos directamente, no con texto de
  consola. Los ejemplos deben aclararlo.
- **Evidencia:** `backend/app/parser/parser.py:59-61, 248-267`;
  `backend/app/semantico/analizador.py:284, 238`.

### N6. Reglas del CRUD — "dispositivo inactivo" al crear es incorrecto

- **Sección:** "Validaciones semánticas", "Reglas del CRUD por
  comandos": "La creación registra un dispositivo inactivo o apagado
  según su tipo".
- **Debe decir:** "La creación registra un dispositivo activo con su
  estado inicial (APAGADO, o DESACTIVADA para ALARMA); no permite
  establecer un estado arbitrario en el mismo comando". La creación
  registra `activo=True`; "inactivo" contradice el atributo `activo`
  que el propio documento define para la eliminación lógica.
- **Evidencia:** `backend/app/semantico/analizador.py:210-230`;
  `backend/app/semantico/tabla.py:37-41`.

### N7. Tabla 11 (IR) — LIST_DEVICES tiene un operando "filter" que no existe

- **Sección:** "Representación intermedia", Tabla 11:
  `LIST_DEVICES` — operandos: `filter`.
- **Debe decir:** el generador emite `LIST_DEVICES` sin operandos; la
  columna de operandos debe decir "—" (ninguno), como en `HALT`. Además,
  `JUMP_IF_FALSE` lleva también el temporal (`JUMP_IF_FALSE t2 L1`), no
  solo el destino.
- **Evidencia:** `backend/app/ir/generador.py:107-108`.

### N8. Barreras de optimización — falta HALT; "límites de transacción" no tiene contraparte

- **Sección:** "Optimizaciones", "Barreras de optimización": "SEND_EMAIL,
  NOTIFY, CREATE_DEVICE y DELETE_DEVICE se consideran barreras... El
  optimizador tampoco desplaza instrucciones a través de saltos, lecturas
  o límites de transacción."
- **Debe decir:** las barreras son esos 4 **más HALT** (una escritura
  anterior a `HALT` no se elimina). Además, la IR no tiene ninguna
  instrucción de "límite de transacción" y el optimizador no implementa
  ese concepto: hay que precisar a qué se refiere esa mención o
  eliminarla.
- **Evidencia:** `backend/app/ir/optimizador.py:35-37, 109`.

### N9. Errores — el documento no define los códigos SIN_ ni LEX_UNTERMINATED_STRING, ni los stages SYNTACTIC/SEMANTIC

- **Sección:** "Tokens reconocidos" (Código 2) y "Validaciones
  semánticas" (Tabla 10). El único código de error con ejemplo es
  `LEX_INVALID_CHARACTER`; la prosa menciona la cadena sin cerrar sin
  nombrar su código. En todo el documento no aparecen
  `SIN_UNEXPECTED_TOKEN`, `SIN_INCOMPLETE_INSTRUCTION`,
  `LEX_UNTERMINATED_STRING`, ni los stages `SYNTACTIC` y `SEMANTIC`.
- **Debe decir:** añadir la cobertura completa: los 2 códigos `SIN_`
  (stage `SYNTACTIC`: token inesperado e instrucción incompleta) y el
  código `LEX_UNTERMINATED_STRING` (cadena sin comilla de cierre), con
  sus mensajes. El formato de error (`stage`, `line`, `column`, `code`,
  `message`) del Código 2 es el mismo para las tres fases.
- **Evidencia:** `backend/app/parser/parser.py:50-56`;
  `backend/app/lexer/lexer.py:91-94`;
  `backend/app/semantico/analizador.py:55-72`.

### N10. Tabla 13 — falta la columna `ir_json` de la entidad ejecucion

- **Sección:** "Modelo de base de datos", Tabla 13: `ejecucion` —
  "conserva texto original y estado global". No menciona ningún campo
  para la IR.
- **Debe decir:** la entidad `ejecucion` tiene además `ir_json` (JSONB,
  opcional), que guarda la IR generada de cada programa.
- **Evidencia:** `backend/app/db/models.py:81`;
  `backend/alembic/versions/0001_initial.py:89`.

## Sistema

### S1. Tabla 12: los estados de una ejecución no son los que el sistema usa

- **Sección:** "Funcionamiento del ejecutor", Tabla 12. Estados de una
  ejecución.
- **Dice hoy:** 7 estados: RECEIVED, ANALYZING, READY, RUNNING, SUCCESS,
  PARTIAL y FAILED.
- **Debe decir:** una ejecución solo tiene 3 estados: **COMPLETADA,
  CON_ERRORES o FALLIDA**. El motor devuelve internamente SUCCESS /
  PARTIAL / FAILED y la API los traduce. RECEIVED, ANALYZING, READY y
  RUNNING no existen en ningún sitio del sistema. El contrato §3.2
  también define solo los 3.
- **Evidencia:** `backend/app/ejecutor/motor.py:178-182`;
  `backend/app/main.py:305-308, 393`; grep de
  `RECEIVED|ANALYZING|READY|RUNNING` en `backend/app/`: cero ocurrencias.

### S2. "Cada instrucción se ejecuta en una transacción independiente" no es así en la base de datos

- **Sección:** "Funcionamiento del ejecutor", "Consistencia y
  transacciones": "Cada instrucción de dominio se ejecuta en una
  transacción independiente... Las operaciones compuestas por una sola
  instrucción, como CREAR DISPOSITIVO o CONFIGURAR, se confirman de
  manera atómica."
- **Debe decir:** cada instrucción se aplica de forma independiente **en
  memoria** (una línea con error no revierte las líneas válidas
  anteriores ni en el estado en memoria ni en la respuesta), pero la
  persistencia **no** es por instrucción: toda la ejecución se confirma
  en **una sola transacción al final**. Si ese commit falla, no se
  persiste nada, ni siquiera las líneas válidas.
- **Evidencia:** `backend/app/ejecutor/motor.py:146-190`;
  `backend/app/main.py:312-340` (un solo `db.commit()`);
  `backend/app/db/persistencia.py:1-15` (las funciones hacen `flush()`
  pero NO `commit()`).

### S3. "Cada línea produce un resultado individual": en realidad es cada instrucción IR, y HALT suma un resultado

- **Sección:** "Descripción del sistema", "Reglas generales de
  operación": "Cada línea produce un resultado individual con número de
  línea, estado y mensaje." (El contrato §3.3 dice lo mismo.)
- **Debe decir:** cada **instrucción IR** produce un resultado, no cada
  línea del programa. `HALT` genera su propio resultado OK ("Ejecución
  finalizada") y una condicional (una sola línea) se expande a varias
  instrucciones IR. Además, `linea` es la posición dentro de la lista IR
  (sin contar etiquetas), no la línea del programa.
- **Evidencia:** `backend/app/ejecutor/motor.py:146-190`;
  `backend/app/main.py:393-411`.

### S4. El correo no admite configurar autenticación ni TLS

- **Sección:** "Funcionamiento del ejecutor", "Notificaciones y correo de
  prueba": "Mailpit utiliza el puerto SMTP 1025 de manera predeterminada
  y permite configurar autenticación o TLS cuando se requiera".
- **Debe decir:** el sistema usa SMTP plano sin autenticación ni TLS; no
  existe ninguna variable ni opción para configurarlos. Quitar la
  cláusula o precisar que es una capacidad de Mailpit que el sistema no
  expone.
- **Evidencia:** `backend/app/ejecutor/motor.py:105-122` (`smtplib.SMTP`
  sin `login()` ni `starttls()`).

### S5. El "modo de análisis" (tokens, AST, IR original e IR optimizada) no existe

- **Sección:** "Arquitectura", "Flujo interno de procesamiento": "La
  salida de cada etapa se conserva como evidencia diagnóstica cuando el
  usuario solicita el modo de análisis. El resultado permite observar
  tokens, AST, IR original e IR optimizada, sin acoplar la interfaz a
  las clases internas del backend."
- **Debe decir:** no existe ningún modo de análisis. La consola muestra
  solo: estado de la ejecución, la IR generada, los resultados por
  instrucción, el registro, las notificaciones y los correos. La API no
  devuelve tokens ni AST, y los campos `ir_generado` e `ir_optimizado`
  de la respuesta son **la misma lista** (la IR ya optimizada).
- **Evidencia:** `frontend/src/components/Consola.tsx:150-190`;
  `backend/app/main.py:404-406`
  (`"ir": ir, "ir_generado": ir, "ir_optimizado": ir`).

### S6. Código 8: la DATABASE_URL del documento usa el driver equivocado

- **Sección:** "Instrucciones de instalación", "Variables de entorno",
  Código 8: `DATABASE_URL=postgresql+psycopg://...`.
- **Debe decir:** `DATABASE_URL=postgresql+psycopg2://...` (driver
  `psycopg2`, no `psycopg`). La URL del documento, copiada tal cual,
  falla porque SQLAlchemy no puede cargar el driver `psycopg`.
- **Evidencia:** `backend/requirements.txt:4`
  (`psycopg2-binary==2.9.10`); `docker-compose.yml:38`;
  `backend/.env.example`.

### S7. Código 7: el paso `cp backend/.env.example backend/.env` no tiene efecto

- **Sección:** "Instrucciones de instalación", "Ejecución con Docker
  Compose", Código 7: la puesta en marcha incluye
  `cp backend/.env.example backend/.env` (y
  `cp frontend/.env.example frontend/.env`) antes de
  `docker compose up --build`.
- **Debe decir:** el archivo `backend/.env` no lo lee nada: no hay
  `python-dotenv` en `requirements.txt`, no hay ninguna llamada a
  `load_dotenv` en el backend, `database.py` lee `DATABASE_URL` solo de
  `os.environ` y `backend/.dockerignore` excluye `.env` de la imagen.
  (El paso del frontend sí es válido para desarrollo local: Vite lee
  `frontend/.env` con `npm run dev`.)
- **Evidencia:** `backend/requirements.txt`;
  `backend/app/db/database.py:12-17`; `backend/.dockerignore`;
  `docker-compose.yml:38-40`.

### S8. Anexo "Repositorio GitHub": la lista de ramas está desactualizada

- **Sección:** Anexos, "Repositorio GitHub": "Ramas: main (estable),
  develop (integración) y feature/lexer, feature/parser,
  feature/semantic, feature/executor, feature/frontend y
  feature/docker."
- **Debe decir:** las ramas remotas reales incluyen además
  `feature/diseño-base`, `feature/executor-7`, `feature/api-8`,
  `feature/frontend-9`, `feature/docker-10`, `feature/pruebas-11` y
  `feature/docs`, que son las que aportaron el trabajo fusionado en
  `develop`.
- **Evidencia:** `git branch -a` en el clon.

### S9. `docs/branding.md` referencia archivos que no están en el repositorio

- **Archivo del repo (no del documento de Google):** la tabla "Archivos"
  lista `logo.svg` ("Logo maestro") y `render.py` ("Regenera todos los
  PNG/ICO desde la geometría de `logo.svg`"), y la sección "Estado (PR
  #21)" dice "Si algún icono hay que regenerarlo, usar render.py desde
  la geometría de logo.svg."
- **Debe decir:** ni `logo.svg` ni `render.py` existen en el repositorio.
- **Corrección aplicada en este PR:** se agregaron `docs/logo.svg` y
  `docs/render.py` (el script ahora escribe en `frontend/public/` con
  ruta relativa al repo; verificado: regenera los 5 iconos
  byte-idénticos) y la tabla indica sus rutas.

## Contrato de API (ContratoAPI-CommandFlow)

Discrepancias entre el contrato y el código. Se corrigieron en el
contrato para que describa el sistema entregado (no se tocó el código).

### C1. POST /ejecutar no devuelve `creado_en`, aunque el contrato lo exige

- **Sección del contrato:** §3.2 EjecucionResource ("creado_en (string,
  fecha y hora ISO 8601)") y §4.4 POST /api/v1/ejecutar ("Respuesta 200
  con data como EjecucionResource").
- **Debe decir:** la respuesta de POST /ejecutar no incluye `creado_en`.
  Sí lo incluye el detalle del historial (GET /ejecuciones/{id}).
- **Evidencia:** `backend/app/main.py:399-412`;
  `backend/app/db/persistencia.py:45-55`.

### C2. VALIDATION_ERROR lleva `stage: "VALIDATION"`, fuera del enum del contrato

- **Sección del contrato:** §2 Envoltura base ("Los campos stage
  (LEXICAL, SYNTACTIC o SEMANTIC), line y column solo aparecen en
  errores del motor").
- **Debe decir:** el error 422 por texto vacío o inválido devuelve
  `stage: "VALIDATION"` (con `line: 1, column: 1`), que no es un error
  del motor ni uno de los tres valores del enum. El contrato debe
  ampliar el enum con VALIDATION.
- **Evidencia:** `backend/app/main.py:343-358`.

### C3. El contrato describe un campo `details` que ningún endpoint devuelve

- **Sección del contrato:** §2 Envoltura base ("El campo details solo
  aparece en errores de validación, como lista de {field, message}").
- **Debe decir:** ningún endpoint devuelve `details`; el error
  VALIDATION_ERROR trae solo `code`, `message`, `stage`, `line` y
  `column`.
- **Evidencia:** grep de `details` en `backend/app/main.py`: cero
  ocurrencias.

### C4. POST /ejecutar acepta claves de petición que el contrato no define

- **Sección del contrato:** §4.4 ("Request: {texto: string}").
- **Debe decir:** el backend acepta también `comando`, `instruccion` y
  `command` (toma la primera que sea un string no vacío). Es un
  superconjunto tolerante; el frontend envía `{texto}` y no se ve
  afectado.
- **Evidencia:** `backend/app/main.py:272-281`;
  `frontend/src/services/api.ts`.

### C5. `codigo_error` puede ser EXECUTOR_ERROR, código que el contrato no lista

- **Sección del contrato:** §3.3 ResultadoEjecucionResource
  ("codigo_error: código del motor (LEX_, SIN_ o SEM_) cuando el
  resultado es ERROR") y §5 (tabla de 15 códigos, sin EXECUTOR_ERROR).
- **Debe decir:** los fallos en tiempo de ejecución (por ejemplo,
  SEND_EMAIL sin servidor SMTP) se registran con
  `codigo_error: "EXECUTOR_ERROR"`. El respaldo de `_error_motor` usa
  además `stage: "EXECUTION"`, fuera del enum de stages.
- **Evidencia:** `backend/app/ejecutor/motor.py:255-261`;
  `backend/app/main.py:283-300`.

### C6. DispositivoResource trae un campo `id` extra no definido en el contrato

- **Sección del contrato:** §3.1 DispositivoResource (define
  `identificador`, sin campo `id`).
- **Debe decir:** el backend devuelve `id` **y** `identificador` con el
  mismo valor. El frontend usa `d["id"]`. El contrato debe documentar
  `id` como alias de `identificador`.
- **Evidencia:** `backend/app/main.py:108-121`;
  `backend/app/db/persistencia.py:24-38`;
  `frontend/src/services/api.ts`.

## Desviaciones conocidas (confirmadas, no son errores)

1. **GET /api/v1/dispositivos devuelve una lista simple**, no la
   envoltura del contrato §4.2. Documentado en el propio código como
   coordinado con el issue #9; el frontend la espera así. El detalle
   por id sí usa la envoltura.
2. **El documento habla de SMTP_HOST/SMTP_PORT y el código lee
   MAILPIT_HOST/MAILPIT_PORT.** El propio `backend/.env.example` lo
   advierte. El contrato de API no define esos nombres.

## Verificado sin discrepancias

- Palabras reservadas (27 + 4 + 4), los 7 tipos de token, el ejemplo de
  error léxico del Código 2 (columna 14 y mensaje exactos), Tablas 5, 8
  y 9, 6 de los 8 ejemplos de la Tabla 10, los ejemplos de IR de los
  Códigos 4 y 5 (condicional con `t1`/`t2` y `L1:` exactos), las 2 reglas
  de optimización y el DDL de `dispositivo` del Código 6.
- Los 4 servicios Docker y sus puertos, entrypoint (espera PG → alembic
  → seed → uvicorn), healthchecks, Mailpit 1025/8025, todos los
  endpoints del contrato con su forma, la envoltura base, los 15 códigos
  de error, el fallo parcial de correo sin abortar, la eliminación
  lógica, NOTIFY persistido, las 4 rutas del frontend, consola/panel/
  historial, modo claro/oscuro y la PWA completa (8 archivos en
  `frontend/public/`, manifiesto, sw.js solo en producción).
- La suite: **339 pruebas** (`pytest --collect-only` y corrida completa
  en verde sobre `develop`).
- `docs/gramatica.md` **está actualizado** (tiene CRUD, CLIMA, 5
  dispositivos, IR de 12 y los 8 códigos SEM). La nota que decía que
  seguía en la versión vieja era falsa. Dos observaciones menores del
  mismo archivo: su lista de palabras reservadas omite los 4 estados, y
  repite el operando `filter` de `LIST_DEVICES` (mismo caso que N7).
- Las secciones "Evidencia de pruebas" (pendiente declarado) y
  "Demostración final" (vacía) no son discrepancias: son los pendientes
  que cubre la Parte B de este issue.

## Conteo

**25 discrepancias:** 10 del núcleo (N1–N10) + 9 del sistema (S1–S9) +
6 del contrato (C1–C6).
