# Gramática del lenguaje CommandFlow

Gramática formal del lenguaje de instrucciones, expresada en EBNF.
Es la referencia que la implementación (lexer, parser y AST) debe respetar.
Corresponde a la sección de gramática de `Documentacion-CommandFlow`.

## Convenciones

- Las palabras reservadas se escriben en mayúsculas.
- Los identificadores comienzan con una letra y pueden contener letras,
  dígitos y guion bajo.
- Las cadenas utilizan comillas dobles.
- Los saltos de línea separan instrucciones.
- Los valores numéricos de temperatura se representan como enteros dentro
  del intervalo permitido por el dispositivo CLIMA (16–30 °C).

## Programa (EBNF)

```
programa = instruccion, { SALTO_LINEA, instruccion } ;

instruccion = control | consulta | crud_dispositivo | notificar
            | enviar_correo | configurar_clima | condicional ;

control = ("ENCENDER" | "APAGAR" | "ACTIVAR" | "DESACTIVAR"), identificador ;

consulta = "CONSULTAR", identificador | "LISTAR", "DISPOSITIVOS" ;

crud_dispositivo = crear_dispositivo | actualizar_dispositivo | eliminar_dispositivo ;

crear_dispositivo = "CREAR", "DISPOSITIVO", identificador,
                    "TIPO", tipo_dispositivo,
                    "NOMBRE", cadena,
                    [ "UBICACION", cadena ] ;

actualizar_dispositivo = "ACTUALIZAR", "DISPOSITIVO", identificador,
                         campo_actualizable, valor_campo ;

eliminar_dispositivo = "ELIMINAR", "DISPOSITIVO", identificador ;

campo_actualizable = "NOMBRE" | "UBICACION" ;

valor_campo = cadena ;

tipo_dispositivo = "LED" | "ALARMA" | "VENTILADOR" | "CLIMA" ;

configurar_clima = "CONFIGURAR", identificador,
                   ( "TEMPERATURA", entero | "MODO", modo_clima ) ;

modo_clima = "FRIO" | "VENTILACION" | "AUTOMATICO" ;

notificar = "NOTIFICAR", cadena ;

enviar_correo = "ENVIAR", "CORREO", "A", cadena,
                "MENSAJE", cadena ;

condicional = "SI", identificador, "==", estado,
              "ENTONCES", instruccion ;

identificador = letra, { letra | digito | "_" } ;
estado       = "ENCENDIDO" | "APAGADO" | "ACTIVADA" | "DESACTIVADA" ;
entero       = digito, { digito } ;
cadena       = '"', { caracter_valido }, '"' ;
```

Notas:

- La producción condicional permite que la acción posterior a `ENTONCES`
  sea una instrucción reconocida. En la primera versión la profundidad de
  anidamiento se limita a uno.
- No hay variables definidas por el usuario, ni funciones, ni recursividad.
- La estructura repetitiva `REPETIR` no forma parte del alcance mínimo.

## Tokens

| Token | Patrón o lexema | Ejemplo |
|---|---|---|
| PALABRA_RESERVADA | Conjunto cerrado de comandos y conectores | CREAR, DISPOSITIVO, CONFIGURAR |
| IDENTIFICADOR | `[A-Za-z][A-Za-z0-9_]*` | clima1 |
| CADENA | `"…"` con caracteres válidos | "Sala principal" |
| ENTERO | `[0-9]+` | 24 |
| IGUALDAD | `==` | `==` |
| SALTO_LINEA | `\n` | Separador de instrucciones |
| EOF | Fin de entrada | Fin del programa |

Palabras reservadas: ENCENDER, APAGAR, ACTIVAR, DESACTIVAR, CONSULTAR,
LISTAR, DISPOSITIVOS, NOTIFICAR, ENVIAR, CORREO, A, MENSAJE, SI, ENTONCES,
CREAR, DISPOSITIVO, TIPO, NOMBRE, UBICACION, ACTUALIZAR, ELIMINAR,
CONFIGURAR, TEMPERATURA, MODO, FRIO, VENTILACION, AUTOMATICO, LED, ALARMA,
VENTILADOR, CLIMA.

## Tabla de símbolos inicial

| Identificador | Tipo | Estado | Operaciones permitidas |
|---|---|---|---|
| led1 | LED | APAGADO | ENCENDER, APAGAR, CONSULTAR |
| led2 | LED | ENCENDIDO | ENCENDER, APAGAR, CONSULTAR |
| alarma1 | ALARMA | ACTIVADA | ACTIVAR, DESACTIVAR, CONSULTAR |
| ventilador1 | VENTILADOR | APAGADO | ENCENDER, APAGAR, CONSULTAR |
| clima1 | CLIMA | APAGADO | ENCENDER, APAGAR, CONSULTAR, CONFIGURAR |

Configuración inicial de clima1: temperatura 24 °C, modo AUTOMATICO.

## Código intermedio (IR)

La IR se intercambia como una lista JSON de cadenas, por ejemplo
`["SET_STATE led1 ON", "HALT"]`. Los estados en la IR son `ON` y `OFF`
(el lenguaje sigue usando `ENCENDIDO`/`APAGADO`/`ACTIVADA`/`DESACTIVADA`).

| Instrucción | Operandos | Descripción |
|---|---|---|
| GET_STATE | device_id | Obtiene el estado actual |
| SET_STATE | device_id, state | Modifica el estado |
| COMPARE | left, operator, right | Compara valores |
| JUMP_IF_FALSE | target | Salta si la condición es falsa |
| CREATE_DEVICE | payload | Registra un dispositivo |
| UPDATE_DEVICE | device_id, field, value | Actualiza metadatos |
| DELETE_DEVICE | device_id | Realiza eliminación lógica |
| SET_PROPERTY | device_id, property, value | Configura temperatura o modo |
| LIST_DEVICES | filter | Obtiene dispositivos activos |
| NOTIFY | message | Registra una notificación |
| SEND_EMAIL | recipient, message | Solicita envío SMTP |
| HALT | — | Finaliza la ejecución |

Ejemplo: `ENCENDER led1` → `SET_STATE led1 ON`.

## Optimizaciones

1. **Eliminar instrucciones redundantes:** `SET_STATE led1 ON` dos veces
   seguidas → una sola. Válida solo si `SET_STATE` es idempotente y no
   produce efectos adicionales por ejecución.
2. **Eliminar asignaciones sobrescritas:** `SET_STATE led1 ON` seguido de
   `SET_STATE led1 OFF` sin lectura intermedia → solo `SET_STATE led1 OFF`.
   Válida solo cuando no hay lectura intermedia ni efectos observables.
   La regla también puede aplicarse a `SET_PROPERTY` del clima.

Las operaciones con efectos externos (`SEND_EMAIL`, `NOTIFY`,
`CREATE_DEVICE`, `DELETE_DEVICE`) son barreras: no se eliminan ni se
reordenan. El optimizador tampoco desplaza instrucciones a través de
saltos, lecturas o límites de transacción. Cada optimización debe
justificarse: hay que demostrar que conserva el comportamiento del
programa.

## Errores

| Código | Entrada | Resultado |
|---|---|---|
| LEX_INVALID_CHARACTER | `ENCENDER led1@` | Error léxico: carácter `@` no reconocido |
| LEX_UNTERMINATED_STRING | `ENVIAR CORREO A "a@b.com` | Error léxico: cadena sin comilla de cierre |
| SIN_UNEXPECTED_TOKEN | `ENCENDER led1 led2` | Error sintáctico: token inesperado |
| SIN_INCOMPLETE_INSTRUCTION | `ENCENDER` | Error sintáctico: se esperaba un identificador de dispositivo |
| SEM_DEVICE_NOT_FOUND | `ENCENDER dispositivo99` | Error semántico: dispositivo no existe |
| SEM_OPERATION_NOT_ALLOWED | `ENCENDER alarma1` | Error semántico: operación incompatible con el tipo |
| SEM_INVALID_TEMPERATURE | `CONFIGURAR clima1 TEMPERATURA 40` | Error semántico: temperatura fuera de 16–30 °C |
| SEM_INVALID_CLIMATE_MODE | `CONFIGURAR clima1 MODO CALOR` | Error semántico: modo fuera del catálogo de CLIMA |

Códigos semánticos completos en el documento: SEM_DEVICE_NOT_FOUND,
SEM_DUPLICATE_DEVICE, SEM_OPERATION_NOT_ALLOWED, SEM_STATE_TYPE_MISMATCH,
SEM_INVALID_TEMPERATURE, SEM_INVALID_CLIMATE_MODE, SEM_DEVICE_REQUIRED,
SEM_PROTECTED_FIELD.

## Casos de prueba funcionales

`ENCENDER led1` → LED encendido. `APAGAR led1` → LED apagado.
`ACTIVAR alarma1` → alarma activada. `DESACTIVAR alarma1` → alarma
desactivada. `CONSULTAR led1` → estado actual. `LISTAR DISPOSITIVOS` →
lista de dispositivos. `NOTIFICAR "Prueba"` → notificación registrada.
`ENVIAR CORREO A ...` → correo visible en Mailpit.
`SI led1 == ENCENDIDO ENTONCES APAGAR led1` → ejecución condicional.
`CREAR DISPOSITIVO clima2 TIPO CLIMA NOMBRE "Recámara"` → dispositivo
registrado. `CONFIGURAR clima1 TEMPERATURA 24` → temperatura establecida.
Además, pruebas que demuestren que las optimizaciones conservan los
resultados esperados.
