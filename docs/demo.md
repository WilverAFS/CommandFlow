# Demostración final — CommandFlow

Guion de la demostración para la entrega (issue #11). Dura unos 10
minutos y usa el sistema completo levantado con Docker. Cada paso indica
qué se muestra y qué se espera ver; los resultados esperados coinciden
con las 13 pruebas funcionales obligatorias de la consigna y con los 9
escenarios ampliados de la Tabla 15 de `Documentacion-CommandFlow`.

Las pruebas automatizadas que respaldan este guion están en
`backend/tests/test_integracion.py` (`pytest tests/` en `backend/`):
23 pruebas en verde sin Docker ni Mailpit real.

## 0. Preparación

Requisitos: Docker con `docker compose`, un navegador y nada más
(ni cuentas de correo reales: el correo va a Mailpit, el SMTP de
pruebas).

```bash
docker compose up --build
```

O, para comprobar el stack entero antes de la demo (incluido el correo
en Mailpit):

```bash
sh scripts/verificar_docker.sh
```

Abrir tres pestañas:

| Pestaña | URL | Para mostrar |
|---|---|---|
| Aplicación | http://localhost:5173 | Consola, panel e historial |
| API (docs) | http://localhost:8000/docs | La API que usa la consola |
| Mailpit | http://localhost:8025 | La bandeja de correos de prueba |

## 1. La consola y el panel (flujo completo)

En http://localhost:5173, pestaña **Consola**. Cada comando se escribe,
se pulsa **Ejecutar** y el panel se actualiza sin recargar: es el flujo
consola → API → motor → ejecutor → panel.

| # | Comando en la consola | Resultado esperado |
|---|---|---|
| 1 | `ENCENDER led1` | led1 pasa a ENCENDIDO en el panel; la respuesta muestra la IR `SET_STATE led1 ON, HALT` |
| 2 | `CONSULTAR led1` | El registro muestra `led1 está ENCENDIDO` |
| 3 | `SI led1 == ENCENDIDO ENTONCES APAGAR led1` | led1 vuelve a APAGADO (condicional verdadera) |
| 4 | `ACTIVAR alarma1` | alarma1 queda ACTIVADA |
| 5 | `DESACTIVAR alarma1` | alarma1 queda DESACTIVADA |
| 6 | `LISTAR DISPOSITIVOS` | El registro lista los 5 dispositivos |

## 2. Notificación visible en la interfaz

| # | Comando en la consola | Resultado esperado |
|---|---|---|
| 7 | `NOTIFICAR "Temperatura ajustada"` | La consola muestra la notificación registrada; en **Historial → Notificaciones** aparece `Temperatura ajustada` (no leída) |

## 3. Correo en Mailpit

| # | Comando en la consola | Resultado esperado |
|---|---|---|
| 8 | `ENVIAR CORREO A "demo@local.test" MENSAJE "Prueba"` | La consola muestra `Email enviado a demo@local.test`; en http://localhost:8025 aparece el correo en la bandeja, con asunto `CommandFlow` |

## 4. CRUD y clima (Tabla 15)

La secuencia completa sobre un dispositivo nuevo, paso a paso por la
consola:

| # | Comando en la consola | Resultado esperado |
|---|---|---|
| 9 | `CREAR DISPOSITIVO clima2 TIPO CLIMA NOMBRE "Recámara"` | clima2 aparece en el panel, apagado |
| 10 | `CONSULTAR clima2` | Muestra tipo CLIMA, estado APAGADO y configuración 24 °C / AUTOMATICO |
| 11 | `ACTUALIZAR DISPOSITIVO clima2 UBICACION "Planta alta"` | La tarjeta de clima2 muestra ubicación `Planta alta` |
| 12 | `CONFIGURAR clima2 TEMPERATURA 24` | La tarjeta muestra temperatura objetivo 24 °C |
| 13 | `ENCENDER clima2` | clima2 pasa a ENCENDIDO |
| 14 | `ELIMINAR DISPOSITIVO clima2` | clima2 desaparece del panel |

## 5. Errores (se muestran en la consola con su mensaje y código)

| # | Comando en la consola | Resultado esperado |
|---|---|---|
| 15 | `ENCENDER dispositivo99` | Error semántico `SEM_DEVICE_NOT_FOUND` |
| 16 | `ENCENDER clima2` (tras eliminarlo) | Error semántico `SEM_DEVICE_NOT_FOUND`: dispositivo no disponible |
| 17 | `CONFIGURAR led1 TEMPERATURA 24` | Error semántico `SEM_OPERATION_NOT_ALLOWED`: operación incompatible |
| 18 | `CREAR DISPOSITIVO led1 TIPO LED NOMBRE "Duplicado"` | Error semántico `SEM_DUPLICATE_DEVICE` |
| 19 | `ENCENDER alarma1` | Error semántico `SEM_OPERATION_NOT_ALLOWED` |
| 20 | `ENCENDER` | Error sintáctico `SIN_INCOMPLETE_INSTRUCTION` |
| 21 | `ENCENDER led1@` | Error léxico `LEX_INVALID_CHARACTER` |

## 6. Historial y persistencia

En **Historial** se ven todas las ejecuciones de la demo, de la más
reciente a la más antigua, con su IR y sus resultados por instrucción.
Al recargar la página los dispositivos conservan su estado: la
persistencia está en PostgreSQL (ver `GET /api/v1/ejecuciones` y
`GET /api/v1/dispositivos` en http://localhost:8000/docs).

## 7. Cierre

```bash
docker compose down -v
```

(`-v` borra los datos de PostgreSQL; sin `-v` los datos se conservan
entre arranques.)

## Pendientes conocidos (no bloquean la demo)

- **Verificación real con Docker**: `docker compose up --build` y el
  correo real en Mailpit no se pudieron verificar en el entorno de
  desarrollo (sin Docker); la verificación completa es
  `sh scripts/verificar_docker.sh` en una máquina con Docker.
- **PWA instalable**: los iconos PNG/ICO del manifiesto están en la
  rama `feature/frontend` y hay que copiarlos a `frontend/public/` por
  la web de GitHub (pendiente del issue #9); sin ellos la aplicación
  funciona, pero el manifiesto referencia iconos inexistentes.
