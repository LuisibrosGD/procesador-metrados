import { useId, useState, type KeyboardEvent, type ReactNode } from "react";

export interface Pestana {
  id: string;
  titulo: string;
  contenido: ReactNode;
}

export default function Pestanas({ pestanas }: { pestanas: Pestana[] }) {
  const base = useId();
  const [activa, setActiva] = useState(0);
  const actual = pestanas[activa] ?? pestanas[0];

  function mover(e: KeyboardEvent<HTMLDivElement>) {
    const paso = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
    if (!paso) return;
    e.preventDefault();
    const nueva = (activa + paso + pestanas.length) % pestanas.length;
    setActiva(nueva);
    (e.currentTarget.children[nueva] as HTMLElement).focus();
  }

  return (
    <div>
      <div className="pestanas" role="tablist" onKeyDown={mover}>
        {pestanas.map((p, i) => (
          <button
            key={p.id}
            type="button"
            role="tab"
            id={`${base}-${p.id}`}
            aria-selected={p === actual}
            aria-controls={`${base}-panel`}
            tabIndex={p === actual ? 0 : -1}
            className="pestana"
            onClick={() => setActiva(i)}
          >
            {p.titulo}
          </button>
        ))}
      </div>
      <div className="pestana-panel" role="tabpanel" id={`${base}-panel`} aria-labelledby={`${base}-${actual.id}`}>
        {actual.contenido}
      </div>
    </div>
  );
}
