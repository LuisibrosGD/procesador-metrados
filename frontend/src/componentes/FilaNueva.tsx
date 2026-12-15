import { useEffect, useRef, useState, type FormEvent } from "react";
import { numero } from "../formato";
import { medidasDe, parcialPrevio } from "../medidas";
import type { FilaEntrada, PartidaCatalogo } from "../tipos";
import { entrada, ETIQUETAS, valores, type Textos } from "./camposFila";
import SelectorPartida from "./SelectorPartida";

const VACIA: Textos = { elemento: "", veces: "1" };
export const REGLA = "m → largo; m² → largo × ancho; m³ → largo × ancho × alto; otras unidades → cantidad";

interface Props {
  catalogo: PartidaCatalogo[];
  /** Códigos ya usados en el borrador, del más reciente al más antiguo. */
  recientes: string[];
  onAgregar: (fila: FilaEntrada) => Promise<void>;
}

export default function FilaNueva({ catalogo, recientes, onAgregar }: Props) {
  const [codigo, setCodigo] = useState("");
  const [textos, setTextos] = useState<Textos>(VACIA);
  const [error, setError] = useState("");
  const [guardando, setGuardando] = useState(false);
  const elemento = useRef<HTMLInputElement>(null);
  const [enfocarElemento, setEnfocarElemento] = useState(false);
  const unidad = catalogo.find((p) => p.codigo === codigo)?.unidad ?? null;
  const parcial = unidad === null ? null : parcialPrevio(unidad, valores(unidad, textos));

  const cambiar = (campo: keyof Textos, valor: string) => setTextos({ ...textos, [campo]: valor });

  function elegir(nuevo: string) {
    setCodigo(nuevo);
    setTextos({ elemento: textos.elemento, veces: textos.veces }); // las medidas eran de otra unidad
    setError("");
    setEnfocarElemento(true);
  }

  // Tras elegir una partida, el cursor salta a "Elemento" para seguir escribiendo.
  useEffect(() => {
    if (enfocarElemento && elemento.current) {
      elemento.current.focus();
      setEnfocarElemento(false);
    }
  }, [enfocarElemento, codigo]);

  async function agregar(e: FormEvent) {
    e.preventDefault();
    if (unidad === null) return setError("Elija una partida");
    setGuardando(true);
    setError("");
    try {
      await onAgregar(entrada(codigo, unidad, textos));
      setTextos(VACIA);
    } catch (causa) {
      setError((causa as Error).message);
    } finally {
      setGuardando(false);
    }
  }

  return (
    <form className="panel bloque" aria-label="Agregar una fila" onSubmit={agregar} noValidate>
      <h3 className="panel__titulo">Agregar una fila</h3>
      <p className="tenue">{REGLA}.</p>
      <SelectorPartida catalogo={catalogo} codigo={codigo} recientes={recientes} onElegir={elegir} />
      {unidad === null ? (
        <p className="tenue">Elija una partida para escribir sus medidas.</p>
      ) : (
        <div className="medidas">
          <label className="campo medidas__elemento">
            Elemento
            <input
              ref={elemento}
              type="text"
              maxLength={200}
              placeholder="Zapata Z-1"
              value={textos.elemento}
              onChange={(e) => cambiar("elemento", e.target.value)}
            />
          </label>
          {(["veces", ...medidasDe(unidad)] as const).map((campo) => (
            <label key={campo} className="campo">
              {campo === "veces" ? "Veces" : ETIQUETAS[campo]}
              <input
                type="number"
                min="0"
                step="any"
                value={textos[campo] ?? ""}
                onChange={(e) => cambiar(campo, e.target.value)}
              />
            </label>
          ))}
        </div>
      )}
      {error && (
        <p className="texto-error" role="alert">
          {error}
        </p>
      )}
      <div className="fila-nueva__pie">
        <button type="submit" className="boton boton--primario" disabled={guardando}>
          Agregar
        </button>
        {unidad !== null && (
          <p data-testid="parcial-previo">
            Parcial (vista previa): <strong>{parcial === null ? "—" : `${numero(parcial)} ${unidad}`}</strong>
          </p>
        )}
      </div>
    </form>
  );
}
