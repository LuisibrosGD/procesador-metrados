import { useState } from "react";
import type { Nivel, Observacion } from "../tipos";

const NIVELES: Nivel[] = ["error", "advertencia", "info"];

export default function TablaObservaciones({ observaciones }: { observaciones: Observacion[] }) {
  const [ocultos, setOcultos] = useState<Nivel[]>(["info"]);
  const visibles = observaciones.filter((o) => !ocultos.includes(o.nivel));
  const alternar = (nivel: Nivel) =>
    setOcultos(ocultos.includes(nivel) ? ocultos.filter((n) => n !== nivel) : [...ocultos, nivel]);

  return (
    <div className="bloque">
      <fieldset className="opciones">
        <legend>Niveles a mostrar</legend>
        {NIVELES.map((nivel) => (
          <label key={nivel} className="opcion">
            <input type="checkbox" checked={!ocultos.includes(nivel)} onChange={() => alternar(nivel)} />
            {nivel} ({observaciones.filter((o) => o.nivel === nivel).length})
          </label>
        ))}
      </fieldset>
      {visibles.length < observaciones.length && (
        <p className="tenue">
          Mostrando {visibles.length} de {observaciones.length} · {observaciones.length - visibles.length} ocultas
        </p>
      )}
      <div className="tabla-marco">
        <table className="tabla">
          <thead>
            <tr>
              <th>Nivel</th>
              <th>Archivo</th>
              <th>Ubicación</th>
              <th className="num">Fila</th>
              <th>Código</th>
              <th>Mensaje</th>
            </tr>
          </thead>
          <tbody>
            {visibles.map((o, i) => (
              <tr key={i}>
                <td>
                  <span className={`insignia insignia--${o.nivel}`}>{o.nivel}</span>
                </td>
                <td>{o.archivo}</td>
                <td>{o.ubicacion}</td>
                <td className="num">{o.fila}</td>
                <td>{o.codigo}</td>
                <td>{o.mensaje}</td>
              </tr>
            ))}
            {visibles.length === 0 && (
              <tr>
                <td colSpan={6}>No hay observaciones que mostrar.</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
