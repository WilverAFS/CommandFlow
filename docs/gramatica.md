# Gramática del lenguaje CommandFlow

Gramática formal del lenguaje de instrucciones, expresada en EBNF.
Es la referencia que la implementación (lexer, parser y AST) debe respetar.

## Programa

```
programa     = instruccion, { SALTO_LINEA, instruccion };

instruccion  = encender | apagar | activar | desactivar
             | consultar | listar | notificar | enviar_correo
             | condicional ;

encender     = "ENCENDER", identificador ;
apagar       = "APAGAR", identificador ;
activar      = "ACTIVAR", identificador ;
desactivar   = "DESACTIVAR", identificador ;
consultar    = "CONSULTAR", identificador ;
listar       = "LISTAR", "DISPOSITIVOS" ;
notificar    = "NOTIFICAR", cadena ;
enviar_correo = "ENVIAR", "CORREO", "A", cadena, "MENSAJE", cadena ;
condicional  = "SI", identificador, "==", estado, "ENTONCES", instruccion ;

identificador = letra, { letra | digito | "_" } ;
estado       = "ENCENDIDO" | "APAGADO" | "ACTIVADA" | "DESACTIVADA" ;
cadena       = '"', { caracter }, '"' ;
```

Notas:

- Las palabras reservadas van en mayúsculas (`ENCENDER`, `SI`, `ENTONCES`).
- No hay variables definidas por el usuario, ni funciones, ni recursividad.
- La estructura repetitiva `REPETIR` no forma parte del alcance mínimo.

## Tokens

| Token | Ejemplos |
|---|---|
| Palabra reservada | ENCENDER, APAGAR, ACTIVAR, DESACTIVAR, CONSULTAR, LISTAR, NOTIFICAR, ENVIAR, CORREO, A, MENSAJE, SI, ENTONCES, DISPOSITIVOS |
| Identificador | led1, led2, alarma1, ventilador1 |
| Operador | == |
| Estado | ENCENDIDO, APAGADO, ACTIVADA, DESACTIVADA |
| Cadena | "Hola, esta es una prueba", "usuario@ejemplo.com" |
| Salto de línea | separa instrucciones |

## Tabla de símbolos inicial

| Identificador | Tipo | Estado | Operaciones permitidas |
|---|---|---|---|
| led1 | LED | APAGADO | ENCENDER, APAGAR, CONSULTAR |
| led2 | LED | ENCENDIDO | ENCENDER, APAGAR, CONSULTAR |
| alarma1 | ALARMA | ACTIVADA | ACTIVAR, DESACTIVAR, CONSULTAR |
| ventilador1 | VENTILADOR | APAGADO | ENCENDER, APAGAR, CONSULTAR |

## Código intermedio (IR)

| Instrucción | Descripción |
|---|---|
| GET_STATE | Obtiene el estado de un dispositivo |
| SET_STATE | Modifica el estado |
| COMPARE | Compara dos valores |
| JUMP_IF_FALSE | Realiza un salto condicional |
| NOTIFY | Genera una notificación |
| SEND_EMAIL | Solicita el envío de un correo |
| HALT | Finaliza la ejecución |

Ejemplo: `ENCENDER led1` → `SET_STATE led1 ON`.

## Optimizaciones

1. **Eliminar instrucciones redundantes:** `SET_STATE led1 ON` dos veces
   seguidas → una sola. Válida solo si `SET_STATE` es idempotente y no
   produce efectos adicionales por ejecución.
2. **Eliminar asignaciones sobrescritas:** `SET_STATE led1 ON` seguido de
   `SET_STATE led1 OFF` sin lectura intermedia → solo `SET_STATE led1 OFF`.
   Válida solo cuando no hay lectura intermedia ni efectos observables.

Las operaciones con efectos externos (`SEND_EMAIL`) no se eliminan ni se
reordenan. Cada optimización debe justificarse: hay que demostrar que
conserva el comportamiento del programa.

## Errores

| Entrada | Resultado |
|---|---|
| `ENCENDER led1@` | Error léxico: carácter `@` no reconocido |
| `ENCENDER` | Error sintáctico: se esperaba un identificador de dispositivo |
| `ENCENDER dispositivo99` | Error semántico: dispositivo no existe |
| `ENCENDER alarma1` | Error semántico: operación incompatible con el tipo |

## Casos de prueba funcionales

`ENCENDER led1` → LED encendido. `APAGAR led1` → LED apagado.
`ACTIVAR alarma1` → alarma activada. `DESACTIVAR alarma1` → alarma
desactivada. `CONSULTAR led1` → estado actual. `LISTAR DISPOSITIVOS` →
lista de dispositivos. `NOTIFICAR "Prueba"` → notificación registrada.
`ENVIAR CORREO A ...` → correo visible en Mailpit.
`SI led1 == ENCENDIDO ENTONCES APAGAR led1` → ejecución condicional.
Además, pruebas que demuestren que las optimizaciones conservan los
resultados esperados.
