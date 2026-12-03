import { useEffect, useState } from "react";
import {
  listarNotificaciones,
  marcarNotificacionLeida,
  marcarTodasLeidas,
  type Notificacion,
} from "../services/api";

function fecha(texto: string | null): string {
  if (!texto) return "—";
  return new Date(texto).toLocaleString("es-MX");
}

type Filtro = "todas" | "no-leidas" | "leidas";

/** Notificaciones (GET /api/v1/notificaciones).
 *
 * Se crean con el comando NOTIFICAR desde la consola. Aquí se leen,
 * se filtran por estado (leídas o no leídas) y se marcan como leídas
 * una por una o todas a la vez.
 */
export default function Notificaciones() {
  const [notificaciones, setNotificaciones] = useState<Notificacion[]>([]);
  const [filtro, setFiltro] = useState<Filtro>("todas");
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [mensaje, setMensaje] = useState<string | null>(null);

  async function cargar(f: Filtro) {
    setError(null);
    try {
      const leida =
        f === "todas" ? undefined : f === "leidas" ? true : false;
      setNotificaciones(await listarNotificaciones(leida));
    } catch {
      setError(
        "No se pudo cargar las notificaciones. Verifica que el backend y la base de datos estén corriendo.",
      );
    } finally {
      setCargando(false);
    }
  }

  // La carga vive en promesas (como en App): el efecto solo dispara
  // la petición y el estado cambia en los callbacks, no dentro del
  // efecto en sí. El "cargando" se pone en el evento que cambia el
  // filtro (cambiarFiltro) y al montar ya empieza en true.
  useEffect(() => {
    listarNotificaciones(
      filtro === "todas" ? undefined : filtro === "leidas",
    )
      .then(setNotificaciones)
      .catch(() =>
        setError(
          "No se pudo cargar las notificaciones. Verifica que el backend y la base de datos estén corriendo.",
        ),
      )
      .finally(() => setCargando(false));
  }, [filtro]);

  function cambiarFiltro(f: Filtro) {
    setCargando(true);
    setFiltro(f);
  }

  async function leerUna(id: number) {
    setError(null);
    setMensaje(null);
    try {
      await marcarNotificacionLeida(id);
      setMensaje("Notificación marcada como leída.");
      await cargar(filtro);
    } catch {
      setError("No se pudo marcar la notificación como leída.");
    }
  }

  async function leerTodas() {
    setError(null);
    setMensaje(null);
    try {
      const datos = await marcarTodasLeidas();
      setMensaje(
        datos.leidas === 0
          ? "No había notificaciones sin leer."
          : `${datos.leidas} ${datos.leidas === 1 ? "notificación marcada" : "notificaciones marcadas"} como leídas.`,
      );
      await cargar(filtro);
    } catch {
      setError("No se pudo marcar las notificaciones como leídas.");
    }
  }

  const sinLeer = notificaciones.filter((n) => !n.leida).length;

  return (
    <section aria-label="Notificaciones">
      <h2>Notificaciones</h2>

      <div className="fila">
        <div
          className="filtros"
          aria-label="Filtrar por estado"
          role="group"
        >
          {(
            [
              ["todas", "Todas"],
              ["no-leidas", "Sin leer"],
              ["leidas", "Leídas"],
            ] as [Filtro, string][]
          ).map(([valor, texto]) => (
            <button
              key={valor}
              type="button"
              className={filtro === valor ? "chip filtro-activo" : "chip"}
              onClick={() => cambiarFiltro(valor)}
              aria-pressed={filtro === valor}
            >
              {texto}
            </button>
          ))}
        </div>
        <button
          type="button"
          className="boton-secundario"
          onClick={() => void leerTodas()}
          disabled={cargando || sinLeer === 0}
        >
          Leer todas
        </button>
      </div>

      {error && (
        <p role="alert" className="caja-error">
          {error}
        </p>
      )}

      {mensaje && (
        <p role="status" className="estado-ejecucion">
          {mensaje}
        </p>
      )}

      {cargando ? (
        <p>Cargando notificaciones…</p>
      ) : notificaciones.length === 0 ? (
        <p>Sin notificaciones.</p>
      ) : (
        <ul className="lista-notificaciones">
          {notificaciones.map((n) => (
            <li
              key={n.id}
              className={
                n.leida
                  ? "notificacion"
                  : "notificacion notificacion-sin-leer"
              }
            >
              <p>
                {n.mensaje} · {n.leida ? "leída" : "sin leer"} ·{" "}
                {fecha(n.creado_en)}
              </p>
              {!n.leida && (
                <button
                  type="button"
                  className="boton-secundario"
                  onClick={() => void leerUna(n.id)}
                >
                  Marcar como leída
                </button>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
