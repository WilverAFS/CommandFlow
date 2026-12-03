import { useState } from "react";
import {
  ejecutar,
  type DatosEjecucion,
  type ErrorApi,
  type RespuestaEjecutar,
} from "../services/api";

/** Comandos de ejemplo para probar la consola sin escribirlos a mano. */
const EJEMPLOS = [
  "ENCENDER led1",
  "CONFIGURAR clima1 TEMPERATURA 24",
  'CREAR DISPOSITIVO clima2 TIPO CLIMA NOMBRE "Recámara"',
  "CONSULTAR led1",
  "LISTAR DISPOSITIVOS",
] as const;

function estadoClase(estado: string): string {
  if (estado === "COMPLETADA") return "insignia insignia-ok";
  if (estado === "CON_ERRORES") return "insignia insignia-aviso";
  return "insignia insignia-error";
}

/** Consola de instrucciones: el usuario escribe comandos y ve el resultado.
 *
 * Tras cada ejecución avisa al padre (`alEjecutar`) para que el panel
 * vuelva a pedir los dispositivos y se vea el cambio sin recargar.
 *
 * `simple` (dashboard): solo la consola con el botón de ejecutar (▶) en
 * la esquina superior derecha del recuadro y, debajo, un recuadro de
 * salida siempre visible, con área fija para que la pantalla no se
 * desplace: ahí va si se completó bien o si hubo error, y la salida
 * de las operaciones que la tienen (CONSULTAR, LISTAR…). Sin texto de
 * ayuda, sin botón de limpiar, sin ejemplos y sin la salida de IR
 * (eso queda para la vista Consola completa).
 */

/** Mensajes internos de la IR que no son salida para el usuario. */
function esSalida(mensaje: string | null): boolean {
  return (
    mensaje !== null && !mensaje.startsWith("Comparación guardada en ")
  );
}

/** Icono de limpiar (recogedor, `frontend/public/iconos/limpiar.svg`). */
function IconoLimpiar() {
  return (
    <svg viewBox="0 0 100 100" fill="none" stroke="currentColor" strokeWidth="6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M50 8 V36" />
      <path d="M28 44 Q28 36 36 36 H64 Q72 36 72 44 L79 84 Q80 90 74 90 H26 Q20 90 21 84 Z" />
      <path d="M27 58 H73" />
      <path d="M40 72 V90" />
      <path d="M60 72 V90" />
    </svg>
  );
}

export default function Consola({
  alEjecutar,
  simple = false,
}: {
  alEjecutar?: (datos: DatosEjecucion) => void;
  simple?: boolean;
}) {
  const [texto, setTexto] = useState("");
  const [cargando, setCargando] = useState(false);
  const [resultado, setResultado] = useState<DatosEjecucion | null>(null);
  const [errorMotor, setErrorMotor] = useState<ErrorApi | null>(null);
  const [errorRed, setErrorRed] = useState<string | null>(null);

  async function ejecutarTexto(comando: string) {
    const limpio = comando.trim();
    if (!limpio || cargando) return;
    setCargando(true);
    setResultado(null);
    setErrorMotor(null);
    setErrorRed(null);
    try {
      const res: RespuestaEjecutar = await ejecutar(limpio);
      if (!res.success) {
        setErrorMotor(res.error);
        return;
      }
      setResultado(res.data);
      alEjecutar?.(res.data);
    } catch {
      setErrorRed("No se pudo contactar con el backend.");
    } finally {
      setCargando(false);
    }
  }

  if (simple) {
    return (
      <section aria-label="Consola de instrucciones">
        <h2>Consola</h2>
        <div className="consola-simple">
          <label htmlFor="comandos" className="solo-lectores">
            Instrucciones
          </label>
          <textarea
            id="comandos"
            rows={6}
            value={texto}
            onChange={(e) => setTexto(e.target.value)}
            placeholder={"ENCENDER led1"}
          />
          <div className="acciones-consola">
            <button
              type="button"
              className="boton-limpiar"
              onClick={() => {
                setTexto("");
                setResultado(null);
                setErrorMotor(null);
                setErrorRed(null);
              }}
              aria-label="Limpiar consola y salida"
              title="Limpiar"
            >
              <IconoLimpiar />
            </button>
            <button
              type="button"
              className="boton-play"
              onClick={() => void ejecutarTexto(texto)}
              disabled={cargando || texto.trim() === ""}
              aria-label={cargando ? "Ejecutando…" : "Ejecutar"}
              title="Ejecutar"
            >
              ▶
            </button>
          </div>
        </div>

        <div className="salida" aria-live="polite" aria-label="Salida">
          {cargando ? (
            <p>Ejecutando…</p>
          ) : errorRed ? (
            <p role="alert">{errorRed}</p>
          ) : errorMotor ? (
            <>
              <p role="alert">
                <strong>
                  {errorMotor.code}
                  {errorMotor.stage ? ` · ${errorMotor.stage}` : ""}
                  {errorMotor.line !== undefined
                    ? ` · línea ${errorMotor.line}, columna ${errorMotor.column ?? "?"}`
                    : ""}
                </strong>
              </p>
              <p>{errorMotor.message}</p>
            </>
          ) : resultado ? (
            <>
              <p>
                {resultado.estado === "COMPLETADA"
                  ? "✓ Completado correctamente."
                  : "⚠ Completado con errores."}
              </p>
              {resultado.resultados
                .filter((r) => esSalida(r.mensaje))
                .map((r, i) => (
                  <p key={`${r.linea ?? i}-${r.instruccion ?? i}`}>
                    {r.mensaje}
                    {r.codigo_error ? ` (${r.codigo_error})` : ""}
                  </p>
                ))}
            </>
          ) : (
            <p className="salida-vacia">
              Aquí verás el resultado de la ejecución.
            </p>
          )}
        </div>
      </section>
    );
  }

  return (
    <section aria-label="Consola de instrucciones">
      <h2>Consola</h2>
      <p className="ayuda">
        Escribe una o varias instrucciones en español, una por línea. Acepta
        ENCENDER, APAGAR, CONSULTAR, LISTAR, SI…ENTONCES, CREAR /
        ACTUALIZAR / ELIMINAR DISPOSITIVO y CONFIGURAR del clima.
      </p>
      <label htmlFor="comandos">Instrucciones</label>
      <textarea
        id="comandos"
        rows={6}
        value={texto}
        onChange={(e) => setTexto(e.target.value)}
        placeholder={"ENCENDER led1"}
      />
      <div className="fila">
        <button
          type="button"
          onClick={() => void ejecutarTexto(texto)}
          disabled={cargando || texto.trim() === ""}
        >
          {cargando ? "Ejecutando…" : "Ejecutar"}
        </button>
        <button
          type="button"
          className="boton-secundario"
          onClick={() => {
            setTexto("");
            setResultado(null);
            setErrorMotor(null);
            setErrorRed(null);
          }}
        >
          Limpiar
        </button>
      </div>
      <div className="ejemplos" aria-label="Comandos de ejemplo">
        {EJEMPLOS.map((ejemplo) => (
          <button
            key={ejemplo}
            type="button"
            className="chip"
            onClick={() => setTexto(ejemplo)}
          >
            {ejemplo}
          </button>
        ))}
      </div>

      {errorRed && (
        <p role="alert" className="caja-error">
          {errorRed}
        </p>
      )}

      {errorMotor && (
        <div role="alert" className="caja-error">
          <strong>
            {errorMotor.code}
            {errorMotor.stage ? ` · ${errorMotor.stage}` : ""}
            {errorMotor.line !== undefined
              ? ` · línea ${errorMotor.line}, columna ${errorMotor.column ?? "?"}`
              : ""}
          </strong>
          <p>{errorMotor.message}</p>
        </div>
      )}

      {resultado && (
        <div className="resultado" aria-live="polite">
          <p>
            <span className={estadoClase(resultado.estado)}>
              {resultado.estado}
            </span>{" "}
            {resultado.id !== null && <>Ejecución #{resultado.id} · </>}
            {resultado.persistencia.guardado
              ? "Guardada en la base de datos."
              : "No guardada en la base de datos (sin conexión)."}
          </p>
          <h3>IR generada</h3>
          <pre>
            {resultado.ir.length > 0 ? resultado.ir.join("\n") : "(vacía)"}
          </pre>
          <h3>Resultados por instrucción</h3>
          {resultado.resultados.length === 0 ? (
            <p>Sin resultados.</p>
          ) : (
            <ul>
              {resultado.resultados.map((r, i) => (
                <li key={`${r.linea ?? i}-${r.instruccion ?? i}`}>
                  <code>{r.instruccion ?? ""}</code> — {r.resultado}
                  {r.mensaje ? `: ${r.mensaje}` : ""}
                  {r.codigo_error ? ` (${r.codigo_error})` : ""}
                </li>
              ))}
            </ul>
          )}
          {resultado.registro.length > 0 && (
            <>
              <h3>Registro</h3>
              <ul>
                {resultado.registro.map((linea, i) => (
                  <li key={i}>{linea}</li>
                ))}
              </ul>
            </>
          )}
          {resultado.notificaciones.length > 0 && (
            <>
              <h3>Notificaciones</h3>
              <ul>
                {resultado.notificaciones.map((n, i) => (
                  <li key={i}>{n}</li>
                ))}
              </ul>
            </>
          )}
          {resultado.correos.length > 0 && (
            <>
              <h3>Correos</h3>
              <ul>
                {resultado.correos.map((c, i) => (
                  <li key={i}>
                    {c.destinatario} — {c.mensaje} ({c.estado}
                    {c.detalle ? `: ${c.detalle}` : ""})
                  </li>
                ))}
              </ul>
            </>
          )}
        </div>
      )}
    </section>
  );
}
