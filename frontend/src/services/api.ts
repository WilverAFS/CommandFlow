/** Cliente de la API de CommandFlow. */

const BASE =
  import.meta.env.VITE_API_URL ?? "http://localhost:8000/api/v1";

export type Dispositivo = {
  id: string;
  tipo: string;
  estado: string;
  operaciones: string[];
  configuracion?: Record<string, unknown>;
};

export type Salud = {
  success: boolean;
  message: string;
  data: { status: string; database: string; version: string };
};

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

export async function ejecutar(texto: string): Promise<unknown> {
  const respuesta = await fetch(`${BASE}/ejecutar`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ texto }),
  });
  return respuesta.json();
}
