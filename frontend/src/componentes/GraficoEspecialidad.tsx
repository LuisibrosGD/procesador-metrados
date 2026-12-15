import { Bar, BarChart, CartesianGrid, LabelList, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { soles } from "../formato";
import type { CostoEspecialidad } from "../tipos";

const eje = (v: number) => v.toLocaleString("en-US");

/** Barras de una sola serie. Va en un archivo aparte para cargar Recharts solo cuando hace falta. */
export default function GraficoEspecialidad({ datos }: { datos: CostoEspecialidad[] }) {
  const descripcion = datos.map((d) => `${d.especialidad} ${soles(d.costo)}`).join(", ");
  return (
    <div role="img" aria-label={`Costo por especialidad: ${descripcion}`}>
      <ResponsiveContainer width="100%" height={260} initialDimension={{ width: 640, height: 260 }}>
        <BarChart data={datos} margin={{ top: 24, right: 8, bottom: 0, left: 8 }} accessibilityLayer={false}>
          <CartesianGrid vertical={false} stroke="var(--linea)" />
          <XAxis dataKey="especialidad" tickLine={false} stroke="var(--linea-fuerte)" tick={{ fill: "var(--tinta-suave)" }} />
          <YAxis width={80} tickFormatter={eje} tickLine={false} axisLine={false} tick={{ fill: "var(--tinta-suave)" }} />
          <Tooltip
            formatter={(v) => [soles(Number(v)), "Costo"]}
            cursor={{ fill: "var(--petroleo-100)", opacity: 0.5 }}
          />
          <Bar dataKey="costo" fill="var(--grafico)" radius={[4, 4, 0, 0]} maxBarSize={56} isAnimationActive={false}>
            <LabelList dataKey="costo" position="top" formatter={(v) => soles(Number(v)).replace(" ", "\u00a0")} fill="var(--tinta)" fontSize={12} />
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
