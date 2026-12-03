import type { Dispositivo } from "../services/api";

/** Clase de la insignia según el estado del dispositivo. */
function estadoClase(estado: string): string {
  if (estado === "ENCENDIDO" || estado === "ACTIVADA")
    return "insignia insignia-ok";
  return "insignia";
}

/** Detalle de la configuración de un dispositivo (hoy solo el clima). */
function Configuracion({ d }: { d: Dispositivo }) {
  const c = d.configuracion;
  if (!c || Object.keys(c).length === 0) return null;
  const temperatura = c.temperatura;
  const modo = c.modo;
  return (
    <p className="configuracion">
      {temperatura !== undefined && <>Temperatura: {String(temperatura)} °C</>}
      {temperatura !== undefined && modo !== undefined && " · "}
      {modo !== undefined && <>Modo: {String(modo)}</>}
    </p>
  );
}

/** Panel de dispositivos: muestra los dispositivos y su estado actual.
 *
 * Recibe la lista del padre (App), que la vuelve a pedir tras cada
 * ejecución en la consola: así un ENCENDER led1 se ve en el panel sin
 * recargar la página. Los eliminados lógicamente (activo=false) ya no
 * los devuelve GET /api/v1/dispositivos y no aparecen aquí.
 */
export default function PanelDispositivos({
  dispositivos,
}: {
  dispositivos: Dispositivo[];
}) {
  return (
    <section aria-label="Panel de dispositivos">
      <h2>Dispositivos</h2>
      {dispositivos.length === 0 ? (
        <p>Sin dispositivos. Verifica que el backend esté corriendo.</p>
      ) : (
        <ul className="rejilla-dispositivos">
          {dispositivos.map((d) => (
            <li key={d.id} className="tarjeta-dispositivo">
              <h3>{d.nombre ?? d.id}</h3>
              <p className="tipo-dispositivo">
                {d.id} · {d.tipo}
                {d.ubicacion ? ` · ${d.ubicacion}` : ""}
              </p>
              <p>
                <span className={estadoClase(d.estado)}>{d.estado}</span>
              </p>
              <Configuracion d={d} />
              {d.operaciones.length > 0 && (
                <p className="operaciones">{d.operaciones.join(" · ")}</p>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
