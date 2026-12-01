import type { Dispositivo } from "../services/api";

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
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
