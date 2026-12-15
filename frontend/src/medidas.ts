// Misma regla que `medidas_requeridas` (procesador/registro.py). Solo sirve para la vista previa:
// el parcial que vale es el que devuelve la API.
import type { Medida } from "./tipos";

export type { Medida };

const LARGO: Medida[] = ["largo"];
const AREA: Medida[] = ["largo", "ancho"];
const VOLUMEN: Medida[] = ["largo", "ancho", "alto"];

// Los mismos alias que `_UNIDADES` de procesador/limpieza.py (longitud, área y volumen).
const POR_UNIDAD = new Map<string, Medida[]>([
  ...["m", "ml", "mt", "mts"].map((u) => [u, LARGO] as const),
  ...["m2", "m²", "mt2", "mts2"].map((u) => [u, AREA] as const),
  ...["m3", "m³", "mt3", "mts3"].map((u) => [u, VOLUMEN] as const),
]);

export function medidasDe(unidad: string | null): Medida[] {
  const clave = (unidad ?? "").toLowerCase().replace(/[.\s]/g, "");
  return [...(POR_UNIDAD.get(clave) ?? ["cantidad"])];
}

export type ValoresFila = { veces?: number | null } & Partial<Record<Medida, number | null>>;

export function parcialPrevio(unidad: string | null, fila: ValoresFila): number | null {
  let parcial = 1;
  for (const valor of [fila.veces, ...medidasDe(unidad).map((m) => fila[m])]) {
    if (!(typeof valor === "number" && valor > 0)) return null;
    parcial *= valor;
  }
  return parcial;
}
