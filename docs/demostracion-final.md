# Demostración final — CommandFlow

Texto para la sección «Demostración final» de Documentacion-CommandFlow.
Guion de unos 10 minutos con el sistema completo levantado con Docker.
Los comandos y resultados esperados coinciden con `docs/demo.md` del
repositorio y con las 13 pruebas funcionales obligatorias de la consigna
y los 9 escenarios ampliados de la Tabla 15.

## Preparación

Requisitos: Docker con `docker compose`, un navegador y nada más (el
correo va a Mailpit, el SMTP de pruebas; no se necesita ninguna cuenta de
correo real).

```bash
docker compose up --build
```

Para comprobar el stack entero antes de la demo (incluido el correo en
Mailpit):

```bash
sh scripts/verificar_docker.sh
```

Se abren tres pestañas: la aplicación en http://localhost:5173
(consola, panel e historial), la API en http://localhost:8000/docs y
Mailpit en http://localhost:8025 (bandeja de correos de prueba).
El sistema también está desplegado en https://commandflow.wilverafs.dev
(Mailpit en https://mailpit.commandflow.wilverafs.dev); la demo puede
hacerse ahí sin levantar nada en local.

## 1. La consola y el panel

En la pestaña Consola, cada comando se escribe, se pulsa Ejecutar y el
panel se actualiza sin recargar: es el flujo consola → API → motor →
ejecutor → panel.

Primero `ENCENDER led1`: led1 pasa a ENCENDIDO en el panel y la
respuesta muestra la IR `SET_STATE led1 ON, HALT`. Después
`CONSULTAR led1`: el registro muestra `led1 está ENCENDIDO`. Luego el
condicional `SI led1 == ENCENDIDO ENTONCES APAGAR led1`: la condición es
verdadera y led1 vuelve a APAGADO. Se sigue con `DESACTIVAR alarma1`
(alarma1 queda DESACTIVADA), `ACTIVAR alarma1` (queda ACTIVADA) y
`LISTAR DISPOSITIVOS`, que muestra los 5 dispositivos en el registro.

## 2. Notificación visible en la interfaz

`NOTIFICAR "Temperatura ajustada"`: la consola muestra la notificación
registrada y en Historial → Notificaciones aparece `Temperatura
ajustada` como no leída.

## 3. Correo en Mailpit

`ENVIAR CORREO A "demo@local.test" MENSAJE "Prueba"`: la consola muestra
el correo enviado y la sección Correos con `demo@local.test — Prueba
(enviado)`; en http://localhost:8025 aparece el mensaje en la
bandeja, con asunto `CommandFlow`.

## 4. CRUD y clima (Tabla 15)

La secuencia completa sobre un dispositivo nuevo, paso a paso por la
consola: `CREAR DISPOSITIVO clima2 TIPO CLIMA NOMBRE "Recámara"`
(clima2 aparece en el panel, apagado), `CONSULTAR clima2` (el registro
muestra `clima2 está APAGADO` y la tarjeta muestra tipo CLIMA y
configuración 24 °C / AUTOMATICO),
`ACTUALIZAR DISPOSITIVO clima2 UBICACION "Planta alta"` (la tarjeta de
clima2 muestra la ubicación), `CONFIGURAR clima2 TEMPERATURA 24` (la
tarjeta muestra la temperatura objetivo), `ENCENDER clima2` (pasa a
ENCENDIDO) y `ELIMINAR DISPOSITIVO clima2` (desaparece del panel).

## 5. Errores (con su mensaje y código en la consola)

`ENCENDER dispositivo99` da el error semántico `SEM_DEVICE_NOT_FOUND`;
`ENCENDER clima2` tras eliminarlo, también `SEM_DEVICE_NOT_FOUND`;
`CONFIGURAR led1 TEMPERATURA 24` da `SEM_OPERATION_NOT_ALLOWED`
(operación incompatible con el tipo); `CREAR DISPOSITIVO led1 TIPO LED
NOMBRE "Duplicado"` da `SEM_DUPLICATE_DEVICE`; `ENCENDER alarma1` da
`SEM_OPERATION_NOT_ALLOWED`; `ENCENDER` sin dispositivo da el error
sintáctico `SIN_INCOMPLETE_INSTRUCTION`; y `ENCENDER led1@` da el error
léxico `LEX_INVALID_CHARACTER`.

## 6. Historial y persistencia

En Historial se ven todas las ejecuciones de la demo, de la más reciente
a la más antigua, con su IR y sus resultados por instrucción. Al recargar
la página los dispositivos conservan su estado: la persistencia está en
PostgreSQL (ver `GET /api/v1/ejecuciones` y `GET /api/v1/dispositivos`
en http://localhost:8000/docs).

## 7. Cierre

```bash
docker compose down -v
```

La opción `-v` borra los datos de PostgreSQL; sin `-v` los datos se
conservan entre arranques.
