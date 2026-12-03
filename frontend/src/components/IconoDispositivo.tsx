import { estaActivo, type Dispositivo } from "../services/api";

/** Icono del dispositivo según su tipo; el color depende del estado. */
export default function IconoDispositivo({
  d,
  grande = false,
}: {
  d: Dispositivo;
  grande?: boolean;
}) {
  const activo = estaActivo(d);
  const icono =
    {
      LED: "💡",
      ALARMA: activo ? "🔔" : "🔕",
      VENTILADOR: "🌀",
      CLIMA: "🌡️",
    }[d.tipo] ?? "🔌";
  return (
    <span
      className={`icono-dispositivo ${activo ? "icono-activo" : "icono-inactivo"}${grande ? " icono-grande" : ""}`}
      role="img"
      aria-label={d.tipo}
      title={d.tipo}
    >
      {icono}
    </span>
  );
}

/** Icono del modo del clima (FRIO, VENTILACION o AUTOMATICO). */
export function IconoModo({ modo }: { modo: string }) {
  const icono =
    { FRIO: "❄️", VENTILACION: "🌀", AUTOMATICO: "🔄" }[modo] ?? "❓";
  return (
    <span className="icono-modo" role="img" aria-label={`Modo ${modo}`}>
      {icono}
    </span>
  );
}
