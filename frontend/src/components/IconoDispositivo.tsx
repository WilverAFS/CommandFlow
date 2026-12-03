import type { ReactElement } from "react";
import { estaActivo, type Dispositivo } from "../services/api";

/** Iconos SVG de los dispositivos (los archivos están en
 * `frontend/public/iconos/`). Se pintan en línea con `currentColor`
 * para que el color dependa del estado: verde si está encendido o
 * activo, gris si está apagado o desactivado.
 */

function SvgLed() {
  return (
    <svg viewBox="0 0 100 100" fill="none" stroke="currentColor" strokeWidth="6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M30 56 V40 A20 20 0 0 1 70 40 V56" />
      <path d="M22 56 H78" />
      <path d="M40 56 V90" />
      <path d="M60 56 V80" />
    </svg>
  );
}

function SvgAlarma() {
  return (
    <svg viewBox="0 0 100 100" fill="currentColor" aria-hidden="true">
      <g stroke="currentColor" strokeWidth="5" strokeLinecap="round">
        <path d="M14 44 H24" fill="none" />
        <path d="M22 28 L29 35" fill="none" />
        <path d="M50 16 V26" fill="none" />
        <path d="M71 35 L78 28" fill="none" />
        <path d="M76 44 H86" fill="none" />
      </g>
      <path d="M30 64 V44 A20 20 0 0 1 70 44 V64 Z" />
      <rect x="24" y="68" width="52" height="9" rx="2" />
      <rect x="47.5" y="36" width="5" height="16" rx="2.5" fill="var(--bg, #ffffff)" stroke="none" />
      <circle cx="50" cy="58" r="3.2" fill="var(--bg, #ffffff)" stroke="none" />
    </svg>
  );
}

function SvgVentilador() {
  const aspa =
    "M50 50 C52 34 60 22 72 20 C82 18 86 28 78 36 C70 44 58 48 50 50 Z";
  return (
    <svg viewBox="0 0 100 100" fill="currentColor" aria-hidden="true">
      <path d={aspa} />
      <path d={aspa} transform="rotate(120 50 50)" />
      <path d={aspa} transform="rotate(240 50 50)" />
      <circle cx="50" cy="50" r="9" />
      <circle cx="50" cy="50" r="3.5" fill="var(--bg, #ffffff)" stroke="none" />
      <g stroke="currentColor" strokeWidth="4" strokeLinecap="round" fill="none">
        <path d="M18 26 A34 34 0 0 1 40 14" />
        <path d="M82 74 A34 34 0 0 1 60 86" />
        <path d="M84 38 A34 34 0 0 1 80 58" />
      </g>
    </svg>
  );
}

function SvgClima() {
  return (
    <svg viewBox="0 0 100 100" fill="none" stroke="currentColor" strokeWidth="5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <rect x="12" y="20" width="76" height="32" rx="8" />
      <path d="M22 52 V42 H78 V52" />
      <path d="M74 30 H82" />
      <path d="M26 62 C24 68 28 72 26 78" />
      <path d="M34 62 C32 68 36 72 34 78" />
      <path d="M42 62 C40 68 44 72 42 78" />
      <path d="M50 62 C48 68 52 72 50 78" />
      <path d="M58 62 C56 68 60 72 58 78" />
      <path d="M66 62 C64 68 68 72 66 78" />
      <path d="M74 62 C72 68 76 72 74 78" />
      <path d="M82 62 C80 68 84 72 82 78" />
    </svg>
  );
}

const ICONOS: Record<string, () => ReactElement> = {
  LED: SvgLed,
  ALARMA: SvgAlarma,
  VENTILADOR: SvgVentilador,
  CLIMA: SvgClima,
};

/** Icono del dispositivo según su tipo; el color depende del estado. */
export default function IconoDispositivo({
  d,
  grande = false,
}: {
  d: Dispositivo;
  grande?: boolean;
}) {
  const activo = estaActivo(d);
  const Icono = ICONOS[d.tipo] ?? SvgLed;
  return (
    <span
      className={`icono-dispositivo ${activo ? "icono-activo" : "icono-inactivo"}${grande ? " icono-grande" : ""}`}
      role="img"
      aria-label={d.tipo}
      title={d.tipo}
    >
      <Icono />
    </span>
  );
}
