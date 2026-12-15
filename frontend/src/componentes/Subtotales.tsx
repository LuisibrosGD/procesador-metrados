import { numero } from "../formato";
import type { FilaRegistro } from "../tipos";

/** Suma, por partida, los parciales que devolvió la API. */
export default function Subtotales({ filas }: { filas: FilaRegistro[] }) {
  const porPartida = new Map<string, { descripcion: string; unidad: string; total: number }>();
  for (const f of filas) {
    if (f.parcial === null) continue;
    const previo = porPartida.get(f.codigo);
    porPartida.set(f.codigo, {
      descripcion: f.descripcion ?? "",
      unidad: f.unidad ?? "",
      total: (previo?.total ?? 0) + f.parcial,
    });
  }
  if (porPartida.size === 0) return null;

  return (
    <div className="panel">
      <h3 className="panel__titulo">Subtotal por partida</h3>
      <div className="tabla-marco">
        <table className="tabla" aria-label="Subtotal por partida">
          <thead>
            <tr>
              <th>Código</th>
              <th>Descripción</th>
              <th className="num">Subtotal</th>
              <th>Unidad</th>
            </tr>
          </thead>
          <tbody>
            {[...porPartida].map(([codigo, p]) => (
              <tr key={codigo}>
                <td>{codigo}</td>
                <td>{p.descripcion}</td>
                <td className="num">{numero(p.total)}</td>
                <td>{p.unidad}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
