import type { Dispositivo } from "../services/api";

/** Texto de la configuración de un dispositivo (hoy solo el clima). */
function configuracionTexto(d: Dispositivo): string {
  const c = d.configuracion;
  if (!c || c.temperatura === undefined) return "";
  return ` · ${String(c.temperatura)} °C, ${String(c.modo ?? "")}`;
}

/** Panel de dispositivos: muestra los componentes simulados y su estado. */
export default function PanelDispositivos({
  dispositivos,
}: {
  dispositivos: Dispositivo[];
}) {
  return (
    <section>
      <h2>Dispositivos</h2>
      {dispositivos.length === 0 ? (
        <p>Sin dispositivos. Verifica que el backend esté corriendo.</p>
      ) : (
        <ul>
          {dispositivos.map((d) => (
            <li key={d.id}>
              {d.id} ({d.tipo}): {d.estado}
              {configuracionTexto(d)}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
