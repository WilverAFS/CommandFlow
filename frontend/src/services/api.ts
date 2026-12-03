/** Cliente de la API de CommandFlow.
 *
 * Solo habla con el backend por HTTP (VITE_API_URL). No hay lógica del
 * motor en el cliente: todo lo que se ejecuta pasa por
 * POST /api/v1/ejecutar.
 *
 * Formas que devuelve el backend (ver ContratoAPI y backend/app/main.py):
 * - GET /api/v1/dispositivos: lista simple (array), NO la envoltura
 *   success/message/data. Se mantiene así a propósito: cambiarla
 *   rompería a este cliente (decisión coordinada en el PR #19).
 * - POST /api/v1/ejecutar, GET /api/v1/ejecuciones, GET
 *   /api/v1/notificaciones: envoltura { success, message, data } y,
 *   en error, { success: false, message, data: null, error }.
 */

const BASE =
  import.meta.env.VITE_API_URL ?? "http://localhost:8000/api/v1";

export type Dispositivo = {
  id: string;
  identificador?: string;
  tipo: string;
  nombre?: string;
  ubicacion?: string | null;
  estado: string;
  configuracion?: Record<string, unknown>;
  activo?: boolean;
  operaciones: string[];
};

export type Salud = {
  success: boolean;
  message: string;
  data: { status: string; database: string; version: string };
};

export type ErrorApi = {
  code: string;
  message: string;
  stage?: string;
  line?: number;
  column?: number;
};

export type ResultadoEjecucion = {
  linea: number | null;
  instruccion: string | null;
  resultado: string;
  mensaje: string | null;
  codigo_error: string | null;
  dispositivo: string | null;
};

export type CorreoEnviado = {
  destinatario: string;
  mensaje: string;
  estado: string;
  detalle?: string | null;
};

export type DatosEjecucion = {
  id: number | null;
  texto: string;
  estado: string;
  ir: string[];
  resultados: ResultadoEjecucion[];
  dispositivos: Dispositivo[];
  registro: string[];
  notificaciones: string[];
  correos: CorreoEnviado[];
  persistencia: {
    guardado: boolean;
    ejecucion_id?: number;
    detalle?: string;
  };
};

export type RespuestaEjecutar =
  | { success: true; message: string; data: DatosEjecucion }
  | { success: false; message: string; data: null; error: ErrorApi };

export type EjecucionResumen = {
  id: number;
  texto: string;
  estado: string;
  creado_en: string | null;
};

export type EjecucionDetalle = EjecucionResumen & {
  ir: string[];
  resultados: ResultadoEjecucion[];
};

export type Notificacion = {
  id: number;
  mensaje: string;
  leida: boolean;
  ejecucion_id: number | null;
  creado_en: string | null;
};

/** Si el dispositivo está encendido o activo. */
export function estaActivo(d: Dispositivo): boolean {
  return d.estado === "ENCENDIDO" || d.estado === "ACTIVADA";
}

type Envoltura<T> = {
  success: boolean;
  message: string;
  data: T | null;
  error?: ErrorApi;
};

async function pedir<T>(ruta: string, opciones?: RequestInit): Promise<T> {
  let respuesta: Response;
  try {
    respuesta = await fetch(`${BASE}${ruta}`, opciones);
  } catch {
    throw new Error("No se pudo contactar con el backend.");
  }
  const cuerpo = (await respuesta.json()) as Envoltura<T>;
  if (!respuesta.ok || !cuerpo.success) {
    throw new Error(
      cuerpo.error?.message ?? cuerpo.message ?? "Error de la API.",
    );
  }
  return cuerpo.data as T;
}

export async function salud(): Promise<Salud> {
  const respuesta = await fetch(`${BASE}/health`);
  if (!respuesta.ok) throw new Error("No se pudo consultar la salud de la API");
  return respuesta.json();
}

export async function listarDispositivos(): Promise<Dispositivo[]> {
  const respuesta = await fetch(`${BASE}/dispositivos`);
  if (!respuesta.ok) throw new Error("No se pudo listar los dispositivos");
  return respuesta.json();
}

export async function ejecutar(texto: string): Promise<RespuestaEjecutar> {
  let respuesta: Response;
  try {
    respuesta = await fetch(`${BASE}/ejecutar`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ texto }),
    });
  } catch {
    throw new Error("No se pudo contactar con el backend.");
  }
  // Los errores del motor llegan como 422 con la envoltura de error:
  // se devuelven (no se lanzan) para que la consola los muestre con
  // su código, etapa, línea y columna.
  return respuesta.json() as Promise<RespuestaEjecutar>;
}

export async function listarEjecuciones(): Promise<EjecucionResumen[]> {
  return pedir<EjecucionResumen[]>("/ejecuciones");
}

export async function ejecucionPorId(id: number): Promise<EjecucionDetalle> {
  return pedir<EjecucionDetalle>(`/ejecuciones/${id}`);
}

export async function listarNotificaciones(
  leida?: boolean,
): Promise<Notificacion[]> {
  const consulta =
    leida === undefined ? "" : `?leida=${leida ? "true" : "false"}`;
  return pedir<Notificacion[]>(`/notificaciones${consulta}`);
}

export async function marcarNotificacionLeida(
  id: number,
): Promise<Notificacion> {
  return pedir<Notificacion>(`/notificaciones/${id}/leer`, {
    method: "PATCH",
  });
}

export async function marcarTodasLeidas(): Promise<{ leidas: number }> {
  return pedir<{ leidas: number }>("/notificaciones/leer-todas", {
    method: "POST",
  });
}
