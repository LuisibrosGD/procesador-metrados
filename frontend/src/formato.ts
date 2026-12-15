type Valor = number | null | undefined;

/** `1250.5` → `"1,250.50"`; sin valor → `""`. */
export function numero(v: Valor, decimales = 2): string {
  if (v === null || v === undefined || !Number.isFinite(v)) return "";
  const texto = v.toLocaleString("en-US", {
    minimumFractionDigits: decimales,
    maximumFractionDigits: decimales,
  });
  return /^-[0.,]+$/.test(texto) ? texto.slice(1) : texto;
}

export function soles(v: Valor): string {
  const texto = numero(v);
  if (!texto) return "";
  return texto.startsWith("-") ? `-S/ ${texto.slice(1)}` : `S/ ${texto}`;
}

/** Igual que `formato`, con `+` delante de los valores positivos. */
export function signo(v: Valor, formato: (v: Valor) => string = numero): string {
  const texto = formato(v);
  return v && v > 0 && /[1-9]/.test(texto) ? `+${texto}` : texto;
}

/** `"2026-12-14T18:40:00-05:00"` → `"14/12/2026 18:40"`, con la hora de Lima que envía la API. */
export function fecha(iso: string): string {
  const partes = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}:\d{2})/.exec(iso);
  if (!partes) return iso;
  const [, anio, mes, dia, hora] = partes;
  return `${dia}/${mes}/${anio} ${hora}`;
}

/** Medidas del registro: dos decimales, o tres si los tiene (0.125 no se redondea a 0.13). */
export function medida(v: Valor): string {
  if (v === null || v === undefined) return "";
  return numero(v, Math.abs(v * 100 - Math.round(v * 100)) < 1e-7 ? 2 : 3);
}

/** Monto corto para etiquetas apretadas de un gráfico: "S/ 386 mil", "S/ 99.9 mil", "S/ 1.3 M". */
export function solesCorto(v: number): string {
  const abs = Math.abs(v);
  const [valor, sufijo] = abs >= 1e6 ? [v / 1e6, "M"] : abs >= 1e3 ? [v / 1e3, "mil"] : [v, ""];
  const decimales = sufijo === "" || Math.abs(valor) >= 100 ? 0 : 1;
  const texto = valor.toLocaleString("en-US", { maximumFractionDigits: decimales });
  return `S/ ${texto}${sufijo ? ` ${sufijo}` : ""}`;
}
