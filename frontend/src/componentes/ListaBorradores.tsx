import { useState, type FormEvent } from "react";
import type { BorradorResumen } from "../tipos";

interface Props {
  borradores: BorradorResumen[];
  seleccionado: number | undefined;
  onElegir: (id: number) => void;
  onCrear: (nombre: string) => Promise<void>;
}

export default function ListaBorradores({ borradores, seleccionado, onElegir, onCrear }: Props) {
  const [creando, setCreando] = useState(false);
  const [nombre, setNombre] = useState("");
  const [error, setError] = useState("");
  const [ocupado, setOcupado] = useState(false);

  const cerrar = () => {
    setCreando(false);
    setNombre("");
    setError("");
  };

  async function crear(e: FormEvent) {
    e.preventDefault();
    setOcupado(true);
    setError("");
    try {
      await onCrear(nombre);
      cerrar();
    } catch (causa) {
      setError((causa as Error).message);
    } finally {
      setOcupado(false);
    }
  }

  return (
    <aside className="panel bloque" aria-label="Borradores">
      <h2 className="panel__titulo">Borradores</h2>
      {creando ? (
        <form className="bloque" onSubmit={crear}>
          <label className="campo">
            Nombre del borrador
            <input type="text" autoFocus maxLength={120} value={nombre} onChange={(e) => setNombre(e.target.value)} />
          </label>
          <span className="acciones">
            <button type="submit" className="boton boton--primario boton--pequeno" disabled={ocupado}>
              Crear
            </button>
            <button type="button" className="boton boton--secundario boton--pequeno" onClick={cerrar}>
              Cancelar
            </button>
          </span>
          {error && (
            <p className="texto-error" role="alert">
              {error}
            </p>
          )}
        </form>
      ) : (
        <button type="button" className="boton boton--primario" onClick={() => setCreando(true)}>
          Nuevo borrador
        </button>
      )}
      <ul className="borradores">
        {borradores.map((b) => (
          <li key={b.id}>
            <button
              type="button"
              className="borradores__item"
              aria-current={b.id === seleccionado ? "true" : undefined}
              onClick={() => onElegir(b.id)}
            >
              <span className="borradores__nombre">{b.nombre}</span>
              <span className="tenue">
                {b.n_filas} {b.n_filas === 1 ? "fila" : "filas"}
              </span>
              {b.es_ejemplo && <span className="insignia insignia--info">Ejemplo</span>}
            </button>
          </li>
        ))}
      </ul>
    </aside>
  );
}
