import { useEffect, useId, useRef, useState, type KeyboardEvent, type ReactNode } from "react";
import Icono, { ICONOS } from "./Icono";

interface Props {
  titulo: string;
  onCerrar: () => void;
  children: ReactNode;
  /** chica: confirmaciones; media: buscadores; grande: detalles con tablas. */
  tamano?: "chica" | "media" | "grande";
}

const ENFOCABLES = "input, select, textarea, button, [href], [tabindex]:not([tabindex='-1'])";

/**
 * Ventana modal accesible: Esc y clic fuera la cierran, el foco queda atrapado dentro,
 * la página de fondo no se desplaza y al cerrar el foco vuelve a donde estaba.
 * Para elegir qué recibe el foco al abrir, marque ese elemento con `data-foco-inicial`.
 */
export default function Ventana({ titulo, onCerrar, children, tamano = "media" }: Props) {
  const caja = useRef<HTMLDivElement>(null);
  const id = useId();
  // Se toma al primer render, antes de que un autoFocus interno mueva el foco.
  const [anterior] = useState(() => document.activeElement as HTMLElement | null);

  useEffect(() => {
    const nodo = caja.current;
    if (nodo && !nodo.contains(document.activeElement)) {
      const inicial =
        nodo.querySelector<HTMLElement>("[data-foco-inicial]") ?? nodo.querySelector<HTMLElement>(ENFOCABLES);
      inicial?.focus();
    }
    const desplazamiento = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = desplazamiento;
      // Si al cerrar el foco quedó en la nada (el elemento enfocado desapareció), vuelve al de antes.
      if (!document.activeElement || document.activeElement === document.body) anterior?.focus();
    };
  }, [anterior]);

  function teclas(e: KeyboardEvent<HTMLDivElement>) {
    if (e.key === "Escape") {
      e.preventDefault();
      e.stopPropagation();
      return onCerrar();
    }
    if (e.key !== "Tab") return;
    const enfocables = [...(caja.current?.querySelectorAll<HTMLElement>(ENFOCABLES) ?? [])].filter(
      (el) => !el.hasAttribute("disabled"),
    );
    if (enfocables.length === 0) return;
    const primero = enfocables[0];
    const ultimo = enfocables[enfocables.length - 1];
    if (e.shiftKey && document.activeElement === primero) {
      e.preventDefault();
      ultimo.focus();
    } else if (!e.shiftKey && document.activeElement === ultimo) {
      e.preventDefault();
      primero.focus();
    }
  }

  return (
    <div className="velo" onMouseDown={(e) => e.target === e.currentTarget && onCerrar()}>
      <div
        ref={caja}
        className={`ventana ventana--${tamano}`}
        role="dialog"
        aria-modal="true"
        aria-labelledby={`${id}-titulo`}
        onKeyDown={teclas}
      >
        <div className="ventana__cabecera">
          <h2 id={`${id}-titulo`} className="ventana__titulo">
            {titulo}
          </h2>
          <button type="button" className="boton-icono" aria-label="Cerrar" title="Cerrar" onClick={onCerrar}>
            <Icono d={ICONOS.cerrar} />
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}
