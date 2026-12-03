import Consola from "../components/Consola";
import PanelDispositivos from "../components/PanelDispositivos";
import type { DatosEjecucion, Dispositivo } from "../services/api";

/** Dashboard (ruta /): vista general del sistema.
 *
 * La consola va en su versión simple (solo escribir y ejecutar, con el
 * estado debajo) y los dispositivos en tarjetas compactas (icono,
 * nombre, ubicación y estado por color). El detalle vive en las
 * secciones Consola y Dispositivos.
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
      <Consola alEjecutar={alEjecutar} simple />
      <PanelDispositivos dispositivos={dispositivos} compacto />
    </>
  );
}
