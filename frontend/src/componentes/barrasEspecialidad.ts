import type { Resultado } from "../tipos";

export interface BarraEspecialidad {
  especialidad: string;
  /** Costo en esta versión. */
  costo: number;
  /** Costo en la versión comparada; solo existe si hay comparación. */
  anterior?: number;
}

/**
 * Datos del gráfico por especialidad. Con comparación, cada especialidad trae también su costo
 * en la versión anterior (suma de los parciales anteriores de sus partidas), e incluye las
 * especialidades que existían antes y ya no.
 */
export function barrasEspecialidad(r: Resultado): BarraEspecialidad[] {
  const barras: BarraEspecialidad[] = r.costo_por_especialidad.map((c) => ({ ...c }));
  if (!r.comparacion) return barras;
  const anterior = new Map<string, number>();
  for (const it of r.comparacion.items) {
    anterior.set(it.especialidad, (anterior.get(it.especialidad) ?? 0) + it.parcial_anterior);
  }
  for (const b of barras) b.anterior = anterior.get(b.especialidad) ?? 0;
  for (const [especialidad, costo] of anterior) {
    if (!barras.some((b) => b.especialidad === especialidad)) barras.push({ especialidad, costo: 0, anterior: costo });
  }
  return barras;
}
