import { fecha } from "../formato";
import type { Version } from "../tipos";

interface Props {
  etiqueta: string;
  versiones: Version[];
  valor: number | undefined;
  onCambio: (id: number | undefined) => void;
  /** Texto de la opción «ninguna»; sin él, siempre hay una versión elegida. */
  ninguna?: string;
}

export default function SelectorVersion({ etiqueta, versiones, valor, onCambio, ninguna }: Props) {
  return (
    <label className="campo">
      {etiqueta}
      <select value={valor ?? ""} onChange={(e) => onCambio(e.target.value ? Number(e.target.value) : undefined)}>
        {ninguna && <option value="">{ninguna}</option>}
        {versiones.map((v) => (
          <option key={v.id} value={v.id}>
            {v.nombre} ({fecha(v.fecha)})
          </option>
        ))}
      </select>
    </label>
  );
}
