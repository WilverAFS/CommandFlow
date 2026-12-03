import { useState } from "react";
import type { Dispositivo } from "../services/api";
import IconoDispositivo, { IconoModo } from "./IconoDispositivo";
import { estaActivo } from "../services/api";

/** Tipos de dispositivo para el filtro de la sección Dispositivos. */
const TIPOS = ["LED", "ALARMA", "VENTILADOR", "CLIMA"] as const;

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

/** Configuración compacta del clima (dashboard): la temperatura directa,
 * sin la palabra "temperatura", y el modo con icono, no con palabras.
 */
function ConfiguracionCompacta({ d }: { d: Dispositivo }) {
  const c = d.configuracion;
  if (!c || Object.keys(c).length === 0) return null;
  const temperatura = c.temperatura;
  const modo = c.modo;
  return (
    <p className="configuracion-compacta">
      {temperatura !== undefined && (
        <span className="temperatura">{String(temperatura)}°</span>
      )}
      {modo !== undefined && <IconoModo modo={String(modo)} />}
    </p>
  );
}

/** Panel de dispositivos: muestra los dispositivos y su estado actual.
 *
 * Recibe la lista del padre (App), que la vuelve a pedir tras cada
 * ejecución en la consola: así un ENCENDER led1 se ve en el panel sin
 * recargar la página. Los eliminados lógicamente (activo=false) ya no
 * los devuelve GET /api/v1/dispositivos y no aparecen aquí.
 *
 * `compacto` (dashboard): solo icono, nombre, ubicación y estado por
 * color (borde verde neón si está encendido o activo, gris si está
 * apagado o desactivado); sin palabras para el estado. En la sección
 * Dispositivos (`compacto` falso) la tarjeta es descriptiva: icono,
 * estado con palabras, configuración y operaciones, con filtro por tipo.
 */
export default function PanelDispositivos({
  dispositivos,
  compacto = false,
}: {
  dispositivos: Dispositivo[];
  compacto?: boolean;
}) {
  const [filtro, setFiltro] = useState<string>("Todos");
  const visibles = compacto
    ? dispositivos
    : dispositivos.filter((d) => filtro === "Todos" || d.tipo === filtro);

  return (
    <section aria-label="Panel de dispositivos">
      <h2>Dispositivos</h2>
      {!compacto && (
        <div className="filtros" aria-label="Filtrar por tipo">
          {["Todos", ...TIPOS].map((tipo) => {
            const cantidad =
              tipo === "Todos"
                ? dispositivos.length
                : dispositivos.filter((d) => d.tipo === tipo).length;
            return (
              <button
                key={tipo}
                type="button"
                className={
                  filtro === tipo ? "chip filtro-activo" : "chip"
                }
                onClick={() => setFiltro(tipo)}
                aria-pressed={filtro === tipo}
              >
                {tipo} ({cantidad})
              </button>
            );
          })}
        </div>
      )}
      {visibles.length === 0 ? (
        <p>
          {dispositivos.length === 0
            ? "Sin dispositivos. Verifica que el backend esté corriendo."
            : "Ningún dispositivo de este tipo."}
        </p>
      ) : (
        <ul className="rejilla-dispositivos">
          {visibles.map((d) => (
            <li
              key={d.id}
              className={
                compacto
                  ? `tarjeta-dispositivo ${estaActivo(d) ? "tarjeta-activa" : "tarjeta-inactiva"}`
                  : "tarjeta-dispositivo"
              }
            >
              <IconoDispositivo d={d} grande={compacto} />
              <h3>{d.nombre ?? d.id}</h3>
              {compacto ? (
                <>
                  {d.ubicacion && (
                    <p className="tipo-dispositivo">{d.ubicacion}</p>
                  )}
                  <ConfiguracionCompacta d={d} />
                </>
              ) : (
                <>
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
                </>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
