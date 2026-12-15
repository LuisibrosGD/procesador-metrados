import { numero } from "../formato";
import type { Resultado } from "../tipos";

export default function TablaPresupuesto({ resultado: r }: { resultado: Resultado }) {
  return (
    <div className="tabla-marco">
      <table className="tabla">
        <thead>
          <tr>
            <th>Especialidad</th>
            <th>Código</th>
            <th>Descripción</th>
            <th>Unidad</th>
            <th className="num">Cantidad</th>
            <th className="num">P.U. (S/)</th>
            <th className="num">Parcial (S/)</th>
          </tr>
        </thead>
        <tbody>
          {r.partidas.map((p) => (
            <tr key={`${p.especialidad}|${p.codigo}|${p.unidad}`}>
              <td>{p.especialidad}</td>
              <td>{p.codigo}</td>
              <td>{p.descripcion}</td>
              <td>{p.unidad}</td>
              <td className="num">{numero(p.cantidad)}</td>
              <td className="num">
                {p.precio_unitario === null ? <span className="tenue">sin precio</span> : numero(p.precio_unitario)}
              </td>
              <td className="num">{numero(p.parcial)}</td>
            </tr>
          ))}
        </tbody>
        <tfoot>
          <tr>
            <th colSpan={6}>Costo directo (S/)</th>
            <td className="num">{numero(r.costo_total)}</td>
          </tr>
        </tfoot>
      </table>
    </div>
  );
}
