import { useState } from "react";
import { numero, signo, soles } from "../formato";
import type { Comparacion, Estado } from "../tipos";

const ESTADOS: Record<Estado, { marca: string; clase: string }> = {
  "aumentó": { marca: "▲", clase: "aumento" },
  "disminuyó": { marca: "▼", clase: "disminucion" },
  nueva: { marca: "+", clase: "nueva" },
  eliminada: { marca: "×", clase: "eliminada" },
  "sin cambio": { marca: "=", clase: "igual" },
};

export default function TablaComparacion({ comparacion: c }: { comparacion: Comparacion }) {
  const [todas, setTodas] = useState(false);
  const items = todas ? c.items : c.items.filter((i) => i.estado !== "sin cambio");

  return (
    <div className="bloque">
      <p className="resumen">
        Costo directo: <strong>{soles(c.total_anterior)} → {soles(c.total_nuevo)}</strong>
        {" · Diferencia "}
        <strong>
          {signo(c.diferencia_soles, soles)}
          {c.porcentaje !== null && ` (${signo(c.porcentaje)} %)`}
        </strong>
        {" respecto a "}
        {c.nombre_anterior}
      </p>
      <label className="opcion">
        <input type="checkbox" checked={todas} onChange={(e) => setTodas(e.target.checked)} />
        Mostrar partidas sin cambio
      </label>
      <div className="tabla-marco">
        <table className="tabla">
          <thead>
            <tr>
              <th>Estado</th>
              <th>Código</th>
              <th>Descripción</th>
              <th>Unidad</th>
              <th className="num">Cant. anterior</th>
              <th className="num">Cant. nueva</th>
              <th className="num">Diferencia</th>
              <th className="num">Cambio (%)</th>
              <th className="num">Diferencia (S/)</th>
            </tr>
          </thead>
          <tbody>
            {items.map((i) => (
              <tr key={`${i.especialidad}|${i.codigo}|${i.unidad}`}>
                <td>
                  <span className={`estado estado--${ESTADOS[i.estado].clase}`}>
                    <span aria-hidden="true">{ESTADOS[i.estado].marca}</span>
                    {i.estado}
                  </span>
                </td>
                <td>{i.codigo}</td>
                <td>{i.descripcion}</td>
                <td>{i.unidad}</td>
                <td className="num">{numero(i.cantidad_anterior)}</td>
                <td className="num">{numero(i.cantidad_nueva)}</td>
                <td className="num">{signo(i.diferencia)}</td>
                <td className="num">{signo(i.porcentaje)}</td>
                <td className="num">{signo(i.diferencia_soles)}</td>
              </tr>
            ))}
            {items.length === 0 && (
              <tr>
                <td colSpan={9}>No hay partidas con cambios.</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
