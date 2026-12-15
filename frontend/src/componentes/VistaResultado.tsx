import { lazy, Suspense, type ReactNode } from "react";
import * as api from "../api";
import { fecha, soles } from "../formato";
import type { Resultado } from "../tipos";
import { barrasEspecialidad } from "./barrasEspecialidad";
import BotonDescarga from "./BotonDescarga";
import Pestanas, { type Pestana } from "./Pestanas";
import TablaComparacion from "./TablaComparacion";
import TablaObservaciones from "./TablaObservaciones";
import TablaPresupuesto from "./TablaPresupuesto";

const GraficoEspecialidad = lazy(() => import("./GraficoEspecialidad"));

function Tarjeta({ etiqueta, children }: { etiqueta: string; children: ReactNode }) {
  return (
    <div className="tarjeta" role="group" aria-label={etiqueta}>
      <p className="tarjeta__etiqueta">{etiqueta}</p>
      <p className="tarjeta__valor">{children}</p>
    </div>
  );
}

export default function VistaResultado({ resultado: r }: { resultado: Resultado }) {
  const barras = barrasEspecialidad(r);
  const cuenta = (nivel: string) => r.observaciones.filter((o) => o.nivel === nivel).length;
  const pestanas: Pestana[] = [
    { id: "presupuesto", titulo: "Presupuesto", contenido: <TablaPresupuesto resultado={r} /> },
    {
      id: "observaciones",
      titulo: `Observaciones (${r.observaciones.length})`,
      contenido: <TablaObservaciones observaciones={r.observaciones} />,
    },
  ];
  if (r.comparacion) {
    pestanas.push({
      id: "comparacion",
      titulo: "Comparación",
      contenido: <TablaComparacion comparacion={r.comparacion} />,
    });
  }

  return (
    <section className="resultado">
      <header className="resultado__cabecera">
        <div>
          <h2>{r.nombre}</h2>
          <p className="tenue">{fecha(r.fecha)}</p>
        </div>
        <BotonDescarga texto="Descargar Excel" obtener={() => api.excelVersion(r.id)} />
      </header>
      <div className="tarjetas">
        <Tarjeta etiqueta="Costo directo">{soles(r.costo_total)}</Tarjeta>
        <Tarjeta etiqueta="Partidas">{r.n_partidas}</Tarjeta>
        <Tarjeta etiqueta="Errores / advertencias">
          {cuenta("error")} / {cuenta("advertencia")}
        </Tarjeta>
      </div>
      <div className="panel">
        <h3 className="panel__titulo">Costo por especialidad (S/)</h3>
        {barras.length === 0 ? (
          <p className="tenue">No hay partidas para graficar.</p>
        ) : (
          <Suspense fallback={<div className="grafico-espera" />}>
            <GraficoEspecialidad
              datos={barras}
              nombreAnterior={r.comparacion?.nombre_anterior}
              nombreActual={r.nombre}
            />
          </Suspense>
        )}
      </div>
      <Pestanas pestanas={pestanas} />
    </section>
  );
}
