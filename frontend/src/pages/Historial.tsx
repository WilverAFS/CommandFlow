import { useEffect, useState } from "react";
import {
  ejecucionPorId,
  listarEjecuciones,
  type EjecucionDetalle,
  type EjecucionResumen,
} from "../services/api";

function fecha(texto: string | null): string {
  if (!texto) return "—";
  return new Date(texto).toLocaleString("es-MX");
}

/** Historial de ejecuciones (GET /api/v1/ejecuciones).
 *
 * Si el backend o la base de datos no responden, muestra el error y un
 * botón de reintento en lugar de romperse: el historial vive solo en
 * la base de datos (PR #19), así que sin ella no hay nada que listar.
 *
 * Las notificaciones ya no viven aquí: tienen su propia sección en el
 * menú (Notificaciones).
 */
export default function Historial() {
  const [ejecuciones, setEjecuciones] = useState<EjecucionResumen[]>([]);
  const [seleccionada, setSeleccionada] = useState<EjecucionDetalle | null>(
    null,
  );
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function cargar() {
    setCargando(true);
    setError(null);
    try {
      setEjecuciones(await listarEjecuciones());
    } catch {
      setError(
        "No se pudo cargar el historial. Verifica que el backend y la base de datos estén corriendo.",
      );
    } finally {
      setCargando(false);
    }
  }

  useEffect(() => {
    void cargar();
  }, []);

  async function verDetalle(id: number) {
    try {
      setSeleccionada(await ejecucionPorId(id));
    } catch {
      setError("No se pudo cargar el detalle de esa ejecución.");
    }
  }

  return (
    <section aria-label="Historial de ejecuciones">
      <h2>Historial</h2>
      <button type="button" onClick={() => void cargar()} disabled={cargando}>
        {cargando ? "Cargando…" : "Actualizar"}
      </button>

      {error && (
        <p role="alert" className="caja-error">
          {error}
        </p>
      )}

      {cargando ? (
        <p>Cargando historial…</p>
      ) : (
        <>
          {ejecuciones.length === 0 && !error ? (
            <p>Aún no hay ejecuciones registradas.</p>
          ) : (
            <ul className="lista-historial">
              {ejecuciones.map((e) => (
                <li key={e.id}>
                  <button
                    type="button"
                    className="elemento-historial"
                    onClick={() => void verDetalle(e.id)}
                    aria-expanded={seleccionada?.id === e.id}
                  >
                    <strong>#{e.id}</strong> · {e.texto} · {e.estado} ·{" "}
                    {fecha(e.creado_en)}
                  </button>
                </li>
              ))}
            </ul>
          )}

          {seleccionada && (
            <div className="resultado">
              <h3>
                Ejecución #{seleccionada.id} · {seleccionada.estado}
              </h3>
              <p>
                <code>{seleccionada.texto}</code> ·{" "}
                {fecha(seleccionada.creado_en)}
              </p>
              <h4>IR generada</h4>
              <pre>{seleccionada.ir.join("\n")}</pre>
              <h4>Resultados por instrucción</h4>
              <ul>
                {seleccionada.resultados.map((r, i) => (
                  <li key={`${r.linea ?? i}-${r.instruccion ?? i}`}>
                    <code>{r.instruccion ?? ""}</code> — {r.resultado}
                    {r.mensaje ? `: ${r.mensaje}` : ""}
                    {r.codigo_error ? ` (${r.codigo_error})` : ""}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </>
      )}
    </section>
  );
}
