import { medidasDe, type ValoresFila } from "../medidas";
import type { FilaEntrada, Medida } from "../tipos";

export const ETIQUETAS: Record<Medida, string> = {
  largo: "Largo", ancho: "Ancho", alto: "Alto", cantidad: "Cantidad",
};

/** Lo escrito en los campos de una fila, como texto. */
export type Textos = { elemento: string; veces: string } & Partial<Record<Medida, string>>;

const aNumero = (texto = "") => (texto.trim() === "" ? null : Number(texto));

/** Los números de los campos que pide la unidad (para la vista previa). */
export function valores(unidad: string | null, t: Textos): ValoresFila {
  return {
    veces: aNumero(t.veces),
    ...Object.fromEntries(medidasDe(unidad).map((m) => [m, aNumero(t[m])])),
  };
}

/** Cuerpo para la API. La validación la hace ella, que responde en español. */
export function entrada(codigo: string, unidad: string | null, t: Textos): FilaEntrada {
  const v = valores(unidad, t);
  return { ...v, codigo, elemento: t.elemento, veces: v.veces ?? 0 };
}
