# Evidencia de pruebas — CommandFlow

Texto para la sección «Evidencia de pruebas» de Documentacion-CommandFlow.
Todas las cifras salen de corridas reales de la suite (Pytest) sobre la rama
`develop` final; nada está inventado.

## Suite automatizada: 339 pruebas en verde

La suite completa pasa sin fallos: **339 passed, 1 warning** (corrida del
2 de diciembre de 2026 sobre `develop`, Python 3.12, Pytest 8.3.4).
El warning es preexistente y no afecta a ningún resultado.

| Archivo | Casos | Qué cubre |
|---|---|---|
| `backend/tests/test_lexer.py` | 59 | Tokens, palabras reservadas, errores léxicos |
| `backend/tests/test_parser.py` | 50 | Gramática, AST, errores sintácticos |
| `backend/tests/test_semantico.py` | 88 | Tabla de símbolos, los 8 códigos SEM_ |
| `backend/tests/test_ir.py` | 72 | Generación de IR y optimizaciones |
| `backend/tests/test_motor.py` | 22 | Pruebas del motor (casos de la consigna y de la Tabla 15) |
| `backend/tests/test_ejecutor.py` | 10 | Ejecutor (VM), condicionales, correo |
| `backend/tests/test_api_persistencia.py` | 12 | API REST y persistencia en PostgreSQL |
| `backend/tests/test_integracion.py` | 23 | Flujo completo consola → API → motor → panel |
| `backend/tests/test_health.py` | 3 | Salud del servicio |
| **Total** | **339** | |

Cómo reproducirla:

```bash
cd backend
python -m pytest
```

## Las 13 pruebas funcionales obligatorias (consigna, §16)

Están en `backend/tests/test_integracion.py` y todas pasan por la API, como
lo hace la consola web (una petición por comando):

1. `ENCENDER led1` → led1 queda ENCENDIDO.
2. `APAGAR led1` → led1 queda APAGADO.
3. `ACTIVAR alarma1` → alarma1 queda ACTIVADA.
4. `DESACTIVAR alarma1` → alarma1 queda DESACTIVADA.
5. `CONSULTAR led1` → muestra el estado actual sin cambiarlo.
6. `LISTAR DISPOSITIVOS` → lista los 5 dispositivos.
7. `ENCENDER dispositivo99` → error 422 `SEM_DEVICE_NOT_FOUND`.
8. `ENCENDER alarma1` → error 422 `SEM_OPERATION_NOT_ALLOWED`
   (operación incompatible con el tipo).
9. `ENCENDER` (sin dispositivo) → error 422 `SIN_INCOMPLETE_INSTRUCTION`.
10. `ENCENDER led1@` → error 422 `LEX_INVALID_CHARACTER`.
11. `NOTIFICAR "Prueba"` → notificación registrada y visible en
    `GET /api/v1/notificaciones` y en el Historial.
12. `ENVIAR CORREO A "demo@local.test" MENSAJE "Prueba"` → correo enviado
    por SMTP; sin servidor SMTP la ejecución sigue como parcial
    (`CON_ERRORES`), no como fallo.
13. Condicional: `SI led1 == ENCENDIDO ENTONCES APAGAR led1` ejecuta la
    instrucción cuando la condición es verdadera y la salta cuando es
    falsa (probado en ambos sentidos con efecto visible en el panel).

## Los 9 escenarios ampliados (Tabla 15: CRUD y clima por la consola)

También en `backend/tests/test_integracion.py`, como peticiones separadas
(igual que la consola web) y como un solo programa:

1. `CREAR DISPOSITIVO clima2 TIPO CLIMA NOMBRE "Recámara"` → clima2
   aparece apagado, con configuración 24 °C / AUTOMATICO.
2. `CONSULTAR clima2` → muestra tipo CLIMA, estado APAGADO y configuración.
3. `ACTUALIZAR DISPOSITIVO clima2 UBICACION "Planta alta"` → la ubicación
   queda guardada.
4. `CONFIGURAR clima2 TEMPERATURA 24` → temperatura objetivo 24 °C.
5. `ENCENDER clima2` → clima2 queda ENCENDIDO.
6. `ELIMINAR DISPOSITIVO clima2` → desaparece del panel (baja lógica).
7. `ENCENDER clima2` tras eliminarlo → error 422 `SEM_DEVICE_NOT_FOUND`.
8. `CONFIGURAR led1 TEMPERATURA 24` → error 422
   `SEM_OPERATION_NOT_ALLOWED` (un LED no se configura).
9. `CREAR DISPOSITIVO led1 TIPO LED NOMBRE "Duplicado"` → error 422
   `SEM_DUPLICATE_DEVICE`.

Además, las optimizaciones conservan el resultado observable: tres pruebas
comparan la ejecución con y sin optimizar (instrucción redundante,
asignación sobrescrita y reconfiguración de temperatura) y el estado final
de los dispositivos, los correos y las notificaciones son idénticos.

## Un defecto encontrado y corregido durante las pruebas (issue #11)

Al probar la Tabla 15 por la consola se encontró un defecto real: después
de `CREAR DISPOSITIVO clima2` (200), `CONSULTAR clima2` en la siguiente
petición devolvía 422 `SEM_DEVICE_NOT_FOUND`, porque la validación usaba
solo la tabla inicial de 5 dispositivos y no el estado actual del sistema.
En un solo programa de varias líneas sí funcionaba, porque la tabla
evoluciona dentro del programa; el fallo solo aparecía con la consola, que
envía un comando por petición.

La corrección (PR #23) es mínima: la API construye la tabla de símbolos
desde el estado actual de los dispositivos y se la pasa al validador
(`tabla_desde_dicts`); sin tabla, el comportamiento anterior se mantiene.
Sin la corrección, los 2 tests de la Tabla 15 fallan; con ella, los 339
pasan. La secuencia completa se verificó en vivo contra PostgreSQL real:
crear, consultar, actualizar, configurar, encender y eliminar `clima2`
por peticiones separadas, con los errores correspondientes.

## Lo que no cubre Pytest (verificado por separado)

- **Correo real en Mailpit:** el motor solo habla SMTP; Mailpit es SMTP +
  web UI. El envío se verificó contra un servidor SMTP real (el mensaje
  llega con destinatario, asunto `CommandFlow` y cuerpo correctos) y el
  script `scripts/verificar_docker.sh` lo comprueba contra Mailpit en el
  stack de Docker.
- **Docker desde cero:** `docker compose up --build` se verificó el 3 dic
  2026 en la instancia `instance-commandflow` (GCP): los 4 servicios
  levantan a la primera y `scripts/verificar_docker.sh` pasa sus 8
  comprobaciones (salud con base de datos, 5 dispositivos, correo en
  Mailpit). El despliegue público está en
  https://commandflow.wilverafs.dev (Mailpit en
  https://mailpit.commandflow.wilverafs.dev).
- **PWA instalable:** los 8 archivos están en `frontend/public/`
  (`favicon.svg`, `favicon.ico`, `icon-192.png`, `icon-512.png`,
  `icon-maskable-512.png`, `apple-touch-icon.png`,
  `manifest.webmanifest`, `sw.js`) y en preview se sirven con su tipo
  real (las imágenes como `image/png`, el manifiesto como
  `application/manifest+json`); el manifiesto referencia los 3 PNG y
  todos existen.
