import { Bar, BarChart, CartesianGrid, LabelList, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { soles, solesCorto } from "../formato";
import type { BarraEspecialidad } from "./barrasEspecialidad";

const eje = (v: number) => v.toLocaleString("en-US");
const corta = (v: unknown) => solesCorto(Number(v));
const etiqueta = (v: unknown) => soles(Number(v)).replace(" ", " ");

interface Props {
  datos: BarraEspecialidad[];
  /** Con estos dos nombres, y si los datos traen `anterior`, se dibujan dos barras por especialidad. */
  nombreAnterior?: string;
  nombreActual?: string;
}

/** Barras por especialidad. Va en un archivo aparte para cargar Recharts solo cuando hace falta. */
export default function GraficoEspecialidad({ datos, nombreAnterior, nombreActual = "Esta versión" }: Props) {
  const comparar = nombreAnterior !== undefined && datos.some((d) => d.anterior !== undefined);
  const descripcion = comparar
    ? `Costo por especialidad, ${nombreAnterior} frente a ${nombreActual}: ` +
      datos.map((d) => `${d.especialidad} ${soles(d.anterior ?? 0)} → ${soles(d.costo)}`).join(", ")
    : `Costo por especialidad: ${datos.map((d) => `${d.especialidad} ${soles(d.costo)}`).join(", ")}`;

  return (
    <div role="img" aria-label={descripcion}>
      <ResponsiveContainer width="100%" height={comparar ? 300 : 260} initialDimension={{ width: 640, height: 260 }}>
        <BarChart
          data={datos}
          margin={{ top: 24, right: 8, bottom: 0, left: 8 }}
          barGap={10}
          accessibilityLayer={false}
        >
          <CartesianGrid vertical={false} stroke="var(--linea)" />
          <XAxis dataKey="especialidad" tickLine={false} stroke="var(--linea-fuerte)" tick={{ fill: "var(--tinta-suave)" }} />
          <YAxis width={80} tickFormatter={eje} tickLine={false} axisLine={false} tick={{ fill: "var(--tinta-suave)" }} />
          <Tooltip formatter={(v, nombre) => [soles(Number(v)), nombre]} cursor={{ fill: "var(--petroleo-100)", opacity: 0.5 }} />
          {comparar && (
            <>
              <Legend verticalAlign="top" align="right" iconType="square" wrapperStyle={{ paddingBottom: 12 }} />
              <Bar
                dataKey="anterior"
                name={nombreAnterior}
                fill="var(--linea-fuerte)"
                radius={[4, 4, 0, 0]}
                maxBarSize={48}
                isAnimationActive={false}
              >
                <LabelList dataKey="anterior" position="top" formatter={corta} fill="var(--tinta-suave)" fontSize={11} />
              </Bar>
            </>
          )}
          <Bar
            dataKey="costo"
            name={comparar ? nombreActual : "Costo"}
            fill="var(--grafico)"
            radius={[4, 4, 0, 0]}
            maxBarSize={comparar ? 48 : 56}
            isAnimationActive={false}
          >
            <LabelList
              dataKey="costo"
              position="top"
              formatter={comparar ? corta : etiqueta}
              fill="var(--tinta)"
              fontSize={comparar ? 11 : 12}
            />
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
