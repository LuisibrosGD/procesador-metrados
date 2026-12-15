// Cliente de la API. Todos los errores salen como `ErrorApi`, con un mensaje listo para mostrar.
import type {
  Borrador, BorradorResumen, Comparacion, FilaEntrada, FilaRegistro, PartidaCatalogo,
  Resultado, Version,
} from "./tipos";

const BASE = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/+$/, "");
const SIN_CONEXION = "No se pudo conectar con el servidor";
const NOMBRE_RESPALDO = "metrado.xlsx";

export class ErrorApi extends Error {
  constructor(mensaje: string) {
    super(mensaje);
    this.name = "ErrorApi";
  }
}

export interface DatosProceso {
  nombre: string;
  precios?: File;
  compararCon?: number;
}

export interface Excel {
  blob: Blob;
  nombre: string;
}

async function pedir(ruta: string, opciones?: RequestInit): Promise<Response> {
  let respuesta: Response;
  try {
    respuesta = await fetch(`${BASE}${ruta}`, opciones);
  } catch {
    throw new ErrorApi(SIN_CONEXION);
  }
  if (respuesta.ok) return respuesta;
  const cuerpo: unknown = await respuesta.json().catch(() => null);
  const detalle = (cuerpo as { detalle?: unknown } | null)?.detalle;
  throw new ErrorApi(
    typeof detalle === "string" ? detalle : `El servidor respondió con un error (${respuesta.status})`,
  );
}

async function pedirJson<T>(ruta: string, opciones?: RequestInit): Promise<T> {
  const respuesta = await pedir(ruta, opciones);
  try {
    return (await respuesta.json()) as T;
  } catch {
    throw new ErrorApi("Respuesta inesperada del servidor");
  }
}

async function pedirExcel(ruta: string): Promise<Excel> {
  const respuesta = await pedir(ruta);
  const cabecera = respuesta.headers.get("Content-Disposition") ?? "";
  const nombre = /filename="?([^";]+)"?/.exec(cabecera)?.[1] ?? NOMBRE_RESPALDO;
  try {
    return { blob: await respuesta.blob(), nombre };
  } catch {
    throw new ErrorApi(SIN_CONEXION);
  }
}

const enviarJson = (metodo: "POST" | "PUT", cuerpo: unknown): RequestInit => ({
  method: metodo,
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(cuerpo),
});

function formulario(datos: DatosProceso, archivos: File[] = []): RequestInit {
  const cuerpo = new FormData();
  for (const archivo of archivos) cuerpo.append("archivos", archivo);
  if (datos.precios) cuerpo.append("precios", datos.precios);
  cuerpo.append("nombre", datos.nombre);
  if (datos.compararCon !== undefined) cuerpo.append("comparar_con", String(datos.compararCon));
  return { method: "POST", body: cuerpo };
}

/** Pausa que se interrumpe si se cancela. */
function pausar(ms: number, signal?: AbortSignal): Promise<void> {
  return new Promise((listo, cancelado) => {
    const terminar = () => {
      clearTimeout(reloj);
      cancelado(signal?.reason);
    };
    const reloj = setTimeout(() => {
      signal?.removeEventListener("abort", terminar);
      listo();
    }, ms);
    signal?.addEventListener("abort", terminar, { once: true });
  });
}

/**
 * Reintenta `/salud` mientras el servidor gratuito despierta. Se rinde tras `intentos` o al pasar
 * `limiteMs`, lo que ocurra antes; `signal` cancela la espera.
 */
export async function esperarApi({
  intentos = 30,
  pausaMs = 3000,
  limiteMs = 120_000,
  signal,
}: { intentos?: number; pausaMs?: number; limiteMs?: number; signal?: AbortSignal } = {}): Promise<void> {
  const fin = Date.now() + limiteMs;
  for (let intento = 1; ; intento++) {
    signal?.throwIfAborted();
    const control = new AbortController();
    const cortar = () => control.abort();
    signal?.addEventListener("abort", cortar);
    const reloj = setTimeout(cortar, Math.min(30_000, fin - Date.now()));
    try {
      await pedir("/salud", { signal: control.signal });
      return;
    } catch (error) {
      signal?.throwIfAborted();
      if (intento >= intentos || Date.now() + pausaMs >= fin) throw error;
    } finally {
      clearTimeout(reloj);
      signal?.removeEventListener("abort", cortar);
    }
    await pausar(pausaMs, signal);
  }
}

export const procesar = ({ archivos, ...datos }: DatosProceso & { archivos: File[] }) =>
  pedirJson<Resultado>("/procesar", formulario(datos, archivos));
export const procesarEjemplo = () => pedirJson<Resultado>("/procesar-ejemplo", { method: "POST" });

export const versiones = () => pedirJson<Version[]>("/versiones");
export const version = (id: number) => pedirJson<Resultado>(`/versiones/${id}`);
export const excelVersion = (id: number) => pedirExcel(`/versiones/${id}/excel`);
export async function borrarVersion(id: number): Promise<void> {
  await pedir(`/versiones/${id}`, { method: "DELETE" });
}

const rutaComparar = (anterior: number, nueva: number) =>
  `/comparar?anterior=${anterior}&nueva=${nueva}`;
export const comparar = (anterior: number, nueva: number) =>
  pedirJson<Comparacion>(rutaComparar(anterior, nueva));
export const compararExcel = (anterior: number, nueva: number) =>
  pedirExcel(`${rutaComparar(anterior, nueva)}&formato=xlsx`);

export const catalogo = () => pedirJson<PartidaCatalogo[]>("/catalogo");

export const borradores = () => pedirJson<BorradorResumen[]>("/borradores");
export const crearBorrador = (nombre: string) =>
  pedirJson<{ id: number; nombre: string }>("/borradores", enviarJson("POST", { nombre }));
export const borrador = (id: number) => pedirJson<Borrador>(`/borradores/${id}`);
export async function borrarBorrador(id: number): Promise<void> {
  await pedir(`/borradores/${id}`, { method: "DELETE" });
}

export const agregarFila = (id: number, fila: FilaEntrada) =>
  pedirJson<FilaRegistro>(`/borradores/${id}/filas`, enviarJson("POST", fila));
export const editarFila = (id: number, filaId: number, fila: FilaEntrada) =>
  pedirJson<FilaRegistro>(`/borradores/${id}/filas/${filaId}`, enviarJson("PUT", fila));
export async function borrarFila(id: number, filaId: number): Promise<void> {
  await pedir(`/borradores/${id}/filas/${filaId}`, { method: "DELETE" });
}

export const excelBorrador = (id: number) => pedirExcel(`/borradores/${id}/excel`);
export const procesarBorrador = (
  id: number,
  { archivos, ...datos }: DatosProceso & { archivos?: File[] },
) => pedirJson<Resultado>(`/borradores/${id}/procesar`, formulario(datos, archivos));

/** Guarda un archivo en el equipo mediante un enlace temporal. */
export function descargar(blob: Blob, nombre: string): void {
  const url = URL.createObjectURL(blob);
  const enlace = document.createElement("a");
  enlace.href = url;
  enlace.download = nombre;
  document.body.appendChild(enlace);
  enlace.click();
  enlace.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000); // algunos navegadores leen la URL después
}
