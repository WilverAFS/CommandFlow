import Consola from "../components/Consola";
import PanelDispositivos from "../components/PanelDispositivos";
import type { DatosEjecucion, Dispositivo } from "../services/api";

/** Dashboard (ruta /): consola + panel en la misma vista.
 *
 * La consola avisa aquí (vía App) cuando ejecuta algo, para que el
 * panel vuelva a pedir los dispositivos y refleje el cambio.
 */
export default function Dashboard({
  dispositivos,
  alEjecutar,
}: {
  dispositivos: Dispositivo[];
  alEjecutar: (datos: DatosEjecucion) => void;
}) {
  return (
    <>
      <Consola alEjecutar={alEjecutar} />
      <PanelDispositivos dispositivos={dispositivos} />
    </>
  );
}
