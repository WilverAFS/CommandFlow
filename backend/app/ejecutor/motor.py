"""Motor de IR (issue #7) — máquina virtual de CommandFlow.

Consume la IR que produce ``generar_ir_texto(texto)``: una **lista de
cadenas**, por ejemplo::

    generar_ir_texto("ENCENDER led1")
    # ["SET_STATE led1 ON", "HALT"]

    generar_ir_texto("SI led1 == ENCENDIDO ENTONCES APAGAR led1")
    # ["GET_STATE led1 -> t1", "COMPARE t1 == ON -> t2",
    #  "JUMP_IF_FALSE t2 L1", "SET_STATE led1 OFF", "L1:", "HALT"]

El estado que recibe es la forma de ``backend/app/dispositivos.py``:
una lista de dicts con ``id``, ``tipo``, ``estado`` y, para CLIMA,
``configuracion`` con ``temperatura`` y ``modo``. Los 5 iniciales en
``develop`` son led1, led2, alarma1, ventilador1 y clima1
(24 °C, AUTOMATICO).

Decisiones de diseño (issue #7 y Documentacion-CommandFlow):

- **Eliminación lógica.** ``DELETE_DEVICE`` no borra el dict: pone
  ``activo`` en ``False``, como ``TablaSimbolos.marcar_inactivo`` en
  ``app/semantico/tabla.py``. ``dispositivos.py`` no define el campo,
  así que el motor lo añade con valor por defecto ``True`` al cargar
  cada dispositivo; al escribir de vuelta en ``DISPOSITIVOS`` el campo
  ya queda persistido en memoria. ``LIST_DEVICES`` y la lista
  ``dispositivos`` del resultado solo incluyen activos; la lista
  completa (incluidos inactivos) se devuelve en
  ``dispositivos_todos`` para que la API pueda escribirla de vuelta.
- **Transacción por instrucción.** Un error en una línea no aborta
  el programa: se registra en ``resultados`` / ``errores``, se
  conservan las líneas válidas anteriores y la ejecución termina con
  estado ``PARTIAL`` (o ``FAILED`` si ninguna instrucción tuvo éxito).
  Los estados siguen la Tabla 12 de la documentación:
  ``SUCCESS`` / ``PARTIAL`` / ``FAILED``.
- **Correo.** ``SEND_EMAIL`` intenta el envío SMTP contra
  ``MAILPIT_HOST`` / ``MAILPIT_PORT`` (por defecto ``localhost:1025``,
  el servicio ``mailpit`` de ``docker-compose.yml``). Si no hay
  servidor SMTP disponible, la instrucción se registra como ERROR y
  la ejecución continúa como parcial; el envío real por Mailpit queda
  para el issue #11. Para pruebas se puede inyectar un
  ``enviar_correo`` propio: ``MotorIR(..., enviar_correo=func)``.
- **Notificaciones.** ``NOTIFY`` registra el mensaje en
  ``notificaciones`` y en ``registro`` (la persistencia en PostgreSQL
  es del issue #8).
"""

from __future__ import annotations

import copy
import os
import shlex
import smtplib
from email.message import EmailMessage

from app.semantico.tabla import (
    CONFIGURACION_CLIMA_INICIAL,
    ESTADO_INICIAL_POR_TIPO,
    OPERACIONES_POR_TIPO,
)

#: Temperatura permitida para un CLIMA (Tabla 9 de la documentación).
TEMPERATURA_MIN = 16
TEMPERATURA_MAX = 30

#: Modos válidos de un CLIMA.
MODOS_CLIMA_VALIDOS = frozenset({"FRIO", "VENTILACION", "AUTOMATICO"})


def _a_on_off(estado: str) -> str:
    """ENCENDIDO / ACTIVADA -> ON, APAGADO / DESACTIVADA -> OFF."""
    if estado in ("ENCENDIDO", "ACTIVADA"):
        return "ON"
    if estado in ("APAGADO", "DESACTIVADA"):
        return "OFF"
    raise ValueError(f"Estado desconocido: {estado!r}")


def _a_estado(tipo: str, on_off: str) -> str:
    """ON / OFF -> estado del lenguaje según el tipo de dispositivo."""
    if on_off not in ("ON", "OFF"):
        raise ValueError(f"Valor ON/OFF inválido: {on_off!r}")
    if tipo == "ALARMA":
        return "ACTIVADA" if on_off == "ON" else "DESACTIVADA"
    return "ENCENDIDO" if on_off == "ON" else "APAGADO"


def _numero(valor: str):
    try:
        return int(valor)
    except ValueError:
        try:
            return float(valor)
        except ValueError:
            return valor


def _dispositivo_de(op: str, args: list[str]) -> str | None:
    """Identificador afectado por la instrucción, si aplica."""
    if op in {"SET_STATE", "GET_STATE", "SET_PROPERTY", "CREATE_DEVICE", "UPDATE_DEVICE", "DELETE_DEVICE"}:
        return args[0] if args else None
    return None


def _enviar_correo_smtp(destinatario: str, mensaje: str) -> None:
    """Envía un correo al servicio SMTP de pruebas (Mailpit).

    Lee ``MAILPIT_HOST`` y ``MAILPIT_PORT`` del entorno; en Docker
    Compose el backend recibe ``MAILPIT_HOST=mailpit`` y
    ``MAILPIT_PORT=1025``. Lanza la excepción del SMTP si no hay
    servidor disponible: el motor la convierte en un resultado ERROR
    de esa instrucción, sin abortar el resto del programa.
    """
    host = os.environ.get("MAILPIT_HOST", "localhost")
    puerto = int(os.environ.get("MAILPIT_PORT", "1025"))
    correo = EmailMessage()
    correo["From"] = "commandflow@localhost"
    correo["To"] = destinatario
    correo["Subject"] = "CommandFlow"
    correo.set_content(mensaje)
    with smtplib.SMTP(host, puerto, timeout=5) as servidor:
        servidor.send_message(correo)


class MotorIR:
    """Ejecuta una lista de instrucciones IR sobre dispositivos en memoria."""

    def __init__(self, dispositivos: list[dict] | None = None, enviar_correo=None) -> None:
        self.dispositivos: dict[str, dict] = {}
        for d in dispositivos or []:
            copia = copy.deepcopy(d)
            # `dispositivos.py` no define `activo`; por defecto todo
            # dispositivo cargado está activo (eliminación lógica, #7).
            copia.setdefault("activo", True)
            self.dispositivos[copia["id"]] = copia
        self.registro: list[str] = []
        self.notificaciones: list[str] = []
        self.correos: list[dict] = []
        self.resultados: list[dict] = []
        self.errores: list[dict] = []
        self._temps: dict[str, object] = {}
        self._enviar_correo = enviar_correo or _enviar_correo_smtp

    # -- API pública -----------------------------------------------------

    def ejecutar(self, ir: list[str]) -> dict:
        lineas, etiquetas = self._preparar(ir)
        pc = 0
        while pc < len(lineas):
            linea = lineas[pc]
            partes = shlex.split(linea)
            if not partes:
                pc += 1
                continue
            op, args = partes[0], partes[1:]
            if op == "HALT":
                self._ok(pc + 1, linea, "Ejecución finalizada.")
                break
            if op == "JUMP_IF_FALSE":
                # El salto es control de flujo, no una instrucción de
                # dominio: no genera resultado propio.
                if not self._temps.get(args[0]):
                    pc = etiquetas[args[1]]
                    continue
                pc += 1
                continue
            try:
                mensaje = self._ejecutar_instruccion(op, args)
            except (ValueError, KeyError, IndexError, smtplib.SMTPException, OSError) as exc:
                self._error(pc + 1, linea, str(exc), _dispositivo_de(op, args))
                pc += 1
                continue
            self._ok(pc + 1, linea, mensaje, _dispositivo_de(op, args))
            pc += 1

        ok = sum(1 for r in self.resultados if r["resultado"] == "OK")
        if not self.errores:
            estado = "SUCCESS"
        elif ok:
            estado = "PARTIAL"
        else:
            estado = "FAILED"
        return {
            "estado": estado,
            "dispositivos": self._activos(),
            "dispositivos_todos": list(self.dispositivos.values()),
            "registro": list(self.registro),
            "notificaciones": list(self.notificaciones),
            "correos": list(self.correos),
            "resultados": list(self.resultados),
            "errores": list(self.errores),
        }

    # -- Despacho --------------------------------------------------------

    def _ejecutar_instruccion(self, op: str, args: list[str]) -> str:
        if op == "SET_STATE":
            self._set_state(args[0], args[1])
            d = self._dispositivo(args[0])
            return f"{args[0]} quedó {d['estado']}."
        if op == "GET_STATE":
            return self._get_state(args)
        if op == "COMPARE":
            self._compare(args)
            return f"Comparación guardada en {args[4]}."
        if op == "SET_PROPERTY":
            self._set_property(args[0], args[1], args[2])
            return f"{args[0]}: {args[1].lower()} = {args[2]}."
        if op == "CREATE_DEVICE":
            self._create_device(args)
            return f"Dispositivo {args[0]} registrado."
        if op == "UPDATE_DEVICE":
            self._update_device(args[0], args[1], args[2])
            return f"{args[0]}: {args[1].lower()} actualizado."
        if op == "DELETE_DEVICE":
            self._delete_device(args[0])
            return f"Dispositivo {args[0]} marcado como inactivo."
        if op == "LIST_DEVICES":
            activos = [d["id"] for d in self._activos()]
            self.registro.extend(activos)
            return f"Dispositivos activos: {', '.join(activos)}."
        if op == "NOTIFY":
            self.notificaciones.append(args[0])
            self.registro.append(args[0])
            return f"Notificación registrada: {args[0]}"
        if op == "SEND_EMAIL":
            destinatario, mensaje = args[0], args[1] if len(args) > 1 else ""
            try:
                self._enviar_correo(destinatario, mensaje)
            except Exception as exc:
                self.correos.append(
                    {"destinatario": destinatario, "mensaje": mensaje, "estado": "error", "detalle": str(exc)}
                )
                raise ValueError(f"No se pudo enviar el correo a {destinatario}: {exc}")
            self.correos.append({"destinatario": destinatario, "mensaje": mensaje, "estado": "enviado"})
            self.registro.append(f"Email enviado a {destinatario}")
            return f"Email enviado a {destinatario}."
        raise ValueError(f"Opcode no soportado: {op}")

    # -- Resultados ------------------------------------------------------

    def _ok(self, linea: int, instruccion: str, mensaje: str, dispositivo: str | None = None) -> None:
        self.resultados.append(
            {
                "linea": linea,
                "instruccion": instruccion,
                "resultado": "OK",
                "mensaje": mensaje,
                "codigo_error": None,
                "dispositivo": dispositivo,
            }
        )

    def _error(self, linea: int, instruccion: str, mensaje: str, dispositivo: str | None = None) -> None:
        error = {
            "linea": linea,
            "instruccion": instruccion,
            "resultado": "ERROR",
            "mensaje": mensaje,
            "codigo_error": "EXECUTOR_ERROR",
            "dispositivo": dispositivo,
        }
        self.resultados.append(error)
        self.errores.append(error)

    # -- Utilidades ------------------------------------------------------

    @staticmethod
    def _preparar(ir: list[str]) -> tuple[list[str], dict[str, int]]:
        lineas: list[str] = []
        etiquetas: dict[str, int] = {}
        for cruda in ir:
            linea = cruda.strip()
            if not linea:
                continue
            if linea.endswith(":") and linea[:-1].strip().startswith("L"):
                etiquetas[linea[:-1].strip()] = len(lineas)
                continue
            lineas.append(linea)
        return lineas, etiquetas

    def _activos(self) -> list[dict]:
        return [d for d in self.dispositivos.values() if d.get("activo", True)]

    def _dispositivo(self, id_: str) -> dict:
        d = self.dispositivos.get(id_)
        if d is None or not d.get("activo", True):
            raise ValueError(f"El dispositivo '{id_}' no existe o no está activo")
        return d

    def _set_state(self, id_: str, on_off: str) -> None:
        d = self._dispositivo(id_)
        d["estado"] = _a_estado(d["tipo"], on_off)

    def _get_state(self, args: list[str]) -> str:
        d = self._dispositivo(args[0])
        if len(args) >= 3 and args[1] == "->":
            self._temps[args[2]] = _a_on_off(d["estado"])
            return f"{args[0]} está {d['estado']}."
        self.registro.append(f"{args[0]} está {d['estado']}")
        return f"{args[0]} está {d['estado']}."

    def _compare(self, args: list[str]) -> None:
        # COMPARE t1 == ON -> t2
        izquierda = self._temps.get(args[0])
        if args[1] != "==":
            raise ValueError(f"Operador no soportado en COMPARE: {args[1]!r}")
        self._temps[args[4]] = str(izquierda) == args[2]

    def _set_property(self, id_: str, propiedad: str, valor: str) -> None:
        d = self._dispositivo(id_)
        if propiedad == "TEMPERATURA":
            numero = _numero(valor)
            if not isinstance(numero, int) or not TEMPERATURA_MIN <= numero <= TEMPERATURA_MAX:
                raise ValueError(
                    f"La temperatura debe estar entre {TEMPERATURA_MIN} y {TEMPERATURA_MAX} °C"
                )
            d.setdefault("configuracion", {})["temperatura"] = numero
        elif propiedad == "MODO":
            if valor not in MODOS_CLIMA_VALIDOS:
                raise ValueError(f"El modo {valor!r} no pertenece al catálogo de CLIMA")
            d.setdefault("configuracion", {})["modo"] = valor
        else:
            d.setdefault("configuracion", {})[propiedad.lower()] = _numero(valor)

    def _create_device(self, args: list[str]) -> None:
        id_, tipo = args[0], args[1]
        if id_ in self.dispositivos:
            raise ValueError(f"El dispositivo '{id_}' ya existe")
        nuevo: dict = {
            "id": id_,
            "tipo": tipo,
            "estado": ESTADO_INICIAL_POR_TIPO.get(tipo, "APAGADO"),
            "nombre": args[2] if len(args) > 2 else id_,
            "activo": True,
            "operaciones": list(OPERACIONES_POR_TIPO.get(tipo, ())),
        }
        if len(args) > 3:
            nuevo["ubicacion"] = args[3]
        if tipo == "CLIMA":
            nuevo["configuracion"] = dict(CONFIGURACION_CLIMA_INICIAL)
        self.dispositivos[id_] = nuevo

    def _update_device(self, id_: str, campo: str, valor: str) -> None:
        d = self._dispositivo(id_)
        if campo in ("TEMPERATURA", "MODO"):
            self._set_property(id_, campo, valor)
        elif campo in ("NOMBRE", "UBICACION"):
            d[campo.lower()] = valor
        else:
            raise ValueError(f"No se puede modificar el campo '{campo}'")

    def _delete_device(self, id_: str) -> None:
        # Eliminación lógica: se conserva el dict con activo=False,
        # como TablaSimbolos.marcar_inactivo.
        d = self._dispositivo(id_)
        d["activo"] = False
