import { useEffect, useId, useMemo, useRef, useState, type KeyboardEvent, type ReactNode } from "react";
import type { PartidaCatalogo } from "../tipos";

const ORDEN = ["Estructuras", "Arquitectura", "Instalaciones"];
const RECIENTES = "Usadas en este borrador";
const MAX_RECIENTES = 5;
const sinTildes = (texto: string) => texto.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();

interface Props {
  catalogo: PartidaCatalogo[];
  codigo: string;
  /** Códigos usados en el borrador, del más reciente al más antiguo. */
  recientes: string[];
  onElegir: (codigo: string) => void;
}

interface Grupo {
  nombre: string;
  partidas: PartidaCatalogo[];
}

/** Resalta cada palabra buscada dentro del texto, sin importar tildes ni mayúsculas. */
function resaltar(texto: string, palabras: string[]): ReactNode {
  if (palabras.length === 0) return texto;
  // Las tildes se quitan carácter por carácter, así los índices coinciden con el texto original.
  const base = [...texto].map((c) => sinTildes(c)).join("");
  if (base.length !== texto.length) return texto;
  const marcado = new Array<boolean>(texto.length).fill(false);
  for (const p of palabras) {
    for (let i = base.indexOf(p); i !== -1; i = base.indexOf(p, i + 1)) marcado.fill(true, i, i + p.length);
  }
  const partes: ReactNode[] = [];
  let inicio = 0;
  for (let i = 1; i <= texto.length; i++) {
    if (i === texto.length || marcado[i] !== marcado[inicio]) {
      const trozo = texto.slice(inicio, i);
      partes.push(marcado[inicio] ? <mark key={inicio}>{trozo}</mark> : trozo);
      inicio = i;
    }
  }
  return partes;
}

/** Campo "Partida": un botón que abre una ventana para buscar y elegir en el catálogo. */
export default function SelectorPartida({ catalogo, codigo, recientes, onElegir }: Props) {
  const [abierta, setAbierta] = useState(false);
  const boton = useRef<HTMLButtonElement>(null);
  const elegida = catalogo.find((p) => p.codigo === codigo);

  // Ctrl+K (o Cmd+K) abre la ventana desde cualquier parte de la página.
  useEffect(() => {
    const atajo = (e: globalThis.KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setAbierta(true);
      }
    };
    document.addEventListener("keydown", atajo);
    return () => document.removeEventListener("keydown", atajo);
  }, []);

  function cerrar() {
    setAbierta(false);
    boton.current?.focus();
  }

  return (
    <div className="campo">
      <span id="etiqueta-partida">Partida</span>
      {elegida ? (
        <div className="partida-elegida">
          <span className="partida-elegida__texto">
            <strong>{elegida.codigo}</strong> · {elegida.descripcion} · {elegida.unidad}
          </span>
          <button ref={boton} type="button" className="boton boton--secundario" onClick={() => setAbierta(true)}>
            Cambiar partida
          </button>
        </div>
      ) : (
        <button
          ref={boton}
          type="button"
          className="selector-partida__disparador"
          aria-haspopup="dialog"
          onClick={() => setAbierta(true)}
        >
          <span aria-hidden="true">🔍</span>
          <span className="selector-partida__invitacion">Elegir partida</span>
          <kbd aria-hidden="true">Ctrl+K</kbd>
        </button>
      )}
      {abierta && (
        <VentanaPartidas
          catalogo={catalogo}
          recientes={recientes}
          onCerrar={cerrar}
          onElegir={(c) => {
            setAbierta(false);
            onElegir(c);
          }}
        />
      )}
    </div>
  );
}

interface PropsVentana {
  catalogo: PartidaCatalogo[];
  recientes: string[];
  onCerrar: () => void;
  onElegir: (codigo: string) => void;
}

function VentanaPartidas({ catalogo, recientes, onCerrar, onElegir }: PropsVentana) {
  const [busqueda, setBusqueda] = useState("");
  const [filtro, setFiltro] = useState("Todas");
  const [activa, setActiva] = useState(0);
  const ventana = useRef<HTMLDivElement>(null);
  const id = useId();

  const especialidades = useMemo(() => {
    const presentes = [...new Set(catalogo.map((p) => p.especialidad))];
    return [...ORDEN.filter((e) => presentes.includes(e)), ...presentes.filter((e) => !ORDEN.includes(e))];
  }, [catalogo]);

  const palabras = sinTildes(busqueda).split(/\s+/).filter(Boolean);
  const coincide = (p: PartidaCatalogo) => {
    const texto = sinTildes(`${p.codigo} ${p.descripcion}`);
    return palabras.every((w) => texto.includes(w));
  };
  const visibles = catalogo.filter((p) => (filtro === "Todas" || p.especialidad === filtro) && coincide(p));

  const grupos: Grupo[] = [];
  if (palabras.length === 0 && filtro === "Todas") {
    const usadas = [...new Set(recientes)]
      .map((c) => catalogo.find((p) => p.codigo === c))
      .filter((p): p is PartidaCatalogo => p !== undefined)
      .slice(0, MAX_RECIENTES);
    if (usadas.length > 0) grupos.push({ nombre: RECIENTES, partidas: usadas });
  }
  for (const e of especialidades) {
    const partidas = visibles.filter((p) => p.especialidad === e);
    if (partidas.length > 0) grupos.push({ nombre: e, partidas });
  }
  const plana = grupos.flatMap((g) => g.partidas.map((p) => ({ grupo: g.nombre, partida: p })));
  const idOpcion = (i: number) => `${id}-opcion-${i}`;

  // Al cambiar la búsqueda o el filtro, la primera opción vuelve a ser la activa.
  useEffect(() => setActiva(0), [busqueda, filtro]);

  useEffect(() => {
    document.getElementById(idOpcion(activa))?.scrollIntoView?.({ block: "nearest" });
  });

  // Mientras la ventana está abierta, la página de fondo no se desplaza.
  useEffect(() => {
    const antes = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = antes;
    };
  }, []);

  function teclas(e: KeyboardEvent<HTMLDivElement>) {
    if (e.key === "Escape") {
      e.preventDefault();
      return onCerrar();
    }
    if (e.key === "Tab") {
      // El foco queda atrapado dentro de la ventana.
      const enfocables = ventana.current?.querySelectorAll<HTMLElement>("input, button");
      if (!enfocables || enfocables.length === 0) return;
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
  }

  function teclasBuscador(e: KeyboardEvent<HTMLInputElement>) {
    if (plana.length === 0) return;
    const mover: Record<string, number> = {
      ArrowDown: Math.min(activa + 1, plana.length - 1),
      ArrowUp: Math.max(activa - 1, 0),
      Home: 0,
      End: plana.length - 1,
    };
    if (e.key in mover) {
      e.preventDefault();
      setActiva(mover[e.key]);
    } else if (e.key === "Enter") {
      e.preventDefault();
      onElegir(plana[activa].partida.codigo);
    }
  }

  let indice = -1;
  return (
    <div className="velo" onMouseDown={(e) => e.target === e.currentTarget && onCerrar()}>
      <div
        ref={ventana}
        className="ventana-partidas"
        role="dialog"
        aria-modal="true"
        aria-labelledby={`${id}-titulo`}
        onKeyDown={teclas}
      >
        <div className="ventana-partidas__cabecera">
          <h3 id={`${id}-titulo`} className="panel__titulo">
            Elegir partida
          </h3>
          <button type="button" className="ventana-partidas__cerrar" aria-label="Cerrar" onClick={onCerrar}>
            ✕
          </button>
        </div>
        <input
          type="text"
          role="combobox"
          aria-label="Buscar partida"
          aria-expanded="true"
          aria-controls={`${id}-lista`}
          aria-activedescendant={plana.length > 0 ? idOpcion(activa) : undefined}
          aria-autocomplete="list"
          className="ventana-partidas__buscador"
          placeholder="Escriba código o descripción, por ejemplo «concreto col»"
          autoComplete="off"
          autoFocus
          value={busqueda}
          onChange={(e) => setBusqueda(e.target.value)}
          onKeyDown={teclasBuscador}
        />
        <div className="ventana-partidas__filtros" aria-label="Especialidad">
          {["Todas", ...especialidades].map((e) => (
            <button
              key={e}
              type="button"
              className="ficha"
              aria-pressed={filtro === e}
              onClick={() => setFiltro(e)}
            >
              {e}
            </button>
          ))}
        </div>
        <div id={`${id}-lista`} role="listbox" aria-label="Partidas" className="ventana-partidas__lista">
          {plana.length === 0 && (
            <p className="tenue ventana-partidas__vacio">
              {busqueda.trim()
                ? `No hay partidas que coincidan con «${busqueda.trim()}»`
                : "No hay partidas en esta especialidad"}
            </p>
          )}
          {grupos.map((g) => (
            <div key={g.nombre} role="group" aria-label={g.nombre}>
              <div className="ventana-partidas__grupo" aria-hidden="true">
                {g.nombre}
              </div>
              {g.partidas.map((p) => {
                indice += 1;
                const i = indice;
                return (
                    <div
                      key={`${g.nombre}-${p.codigo}`}
                      id={idOpcion(i)}
                      role="option"
                      aria-selected={i === activa}
                      data-codigo={p.codigo}
                      className="opcion-partida"
                      onMouseMove={() => i !== activa && setActiva(i)}
                      onClick={() => onElegir(p.codigo)}
                    >
                      <span className="opcion-partida__codigo">{resaltar(p.codigo, palabras)}</span>
                      <span className="opcion-partida__descripcion">{resaltar(p.descripcion, palabras)}</span>
                      <span className="opcion-partida__unidad">{p.unidad}</span>
                    </div>
                );
              })}
            </div>
          ))}
        </div>
        <div className="ventana-partidas__pie tenue">
          <span>
            <kbd>↑</kbd> <kbd>↓</kbd> moverse · <kbd>Enter</kbd> elegir · <kbd>Esc</kbd> cerrar
          </span>
          <span>
            {visibles.length} de {catalogo.length} partidas
          </span>
        </div>
      </div>
    </div>
  );
}
