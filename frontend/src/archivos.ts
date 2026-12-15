// Los mismos límites y mensajes que la API (api/main.py), para avisar antes de enviar.
export const MAX_ARCHIVOS = 10;
const MAX_BYTES = 5 * 1024 * 1024;

const excedido = (f: File) => (f.size > MAX_BYTES ? `El archivo ${f.name} supera 5 MB` : "");

/** Motivo por el que la API rechazaría un metrado; `""` si es válido. */
export function problemaMetrado(f: File): string {
  if (!/\.(xlsx|pdf)$/i.test(f.name)) {
    return `El archivo ${f.name} no es válido: solo se permiten .xlsx y .pdf`;
  }
  return excedido(f);
}

export function problemaPrecios(f: File): string {
  if (!/\.xlsx$/i.test(f.name)) return `La lista de precios ${f.name} no es válida: solo .xlsx`;
  return excedido(f);
}
