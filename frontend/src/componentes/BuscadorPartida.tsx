import { useLayoutEffect, useRef, useState } from "react";
import type { PartidaCatalogo } from "../tipos";

const ORDEN = ["Estructuras", "Arquitectura", "Instalaciones"];
const sinTildes = (texto: string) => texto.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();

interface Props {
  catalogo: PartidaCatalogo[];
  codigo: string;
  onElegir: (codigo: string) => void;
}

/** Lista de partidas agrupada por especialidad, filtrable por código o descripción. */
export default function BuscadorPartida({ catalogo, codigo, onElegir }: Props) {
  const [busqueda, setBusqueda] = useState("");
  const lista = useRef<HTMLSelectElement>(null);
  // Sin elección, el navegador marcaría la primera opción y hacer clic en ella no haría nada.
  useLayoutEffect(() => {
    if (!codigo && lista.current) lista.current.selectedIndex = -1;
  });
  const buscado = sinTildes(busqueda.trim());
  // La elegida se mantiene visible aunque el filtro no la incluya.
  const visibles = catalogo.filter(
    (p) => p.codigo === codigo || sinTildes(`${p.codigo} ${p.descripcion}`).includes(buscado),
  );
  const presentes = [...new Set(visibles.map((p) => p.especialidad))];
  const grupos = [...ORDEN.filter((e) => presentes.includes(e)), ...presentes.filter((e) => !ORDEN.includes(e))];

  return (
    <div className="bloque">
      <label className="campo">
        Buscar partida
        <input
          type="search"
          placeholder="Código o descripción"
          value={busqueda}
          onChange={(e) => setBusqueda(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && e.preventDefault()}
        />
      </label>
      <label className="campo">
        Partida
        <select ref={lista} size={8} value={codigo} onChange={(e) => onElegir(e.target.value)}>
          {grupos.map((grupo) => (
            <optgroup key={grupo} label={grupo}>
              {visibles
                .filter((p) => p.especialidad === grupo)
                .map((p) => (
                  <option key={p.codigo} value={p.codigo}>
                    {p.codigo} – {p.descripcion} ({p.unidad})
                  </option>
                ))}
            </optgroup>
          ))}
        </select>
      </label>
    </div>
  );
}
