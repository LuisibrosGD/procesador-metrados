import Aviso from "./Aviso";
import { useState } from "react";
import * as api from "../api";
import type { Borrador, PartidaCatalogo } from "../tipos";
import BotonDescarga from "./BotonDescarga";
import FilaNueva from "./FilaNueva";
import ProcesarBorrador from "./ProcesarBorrador";
import Subtotales from "./Subtotales";
import TablaFilas from "./TablaFilas";

interface Props {
  borrador: Borrador;
  catalogo: PartidaCatalogo[];
  /** Vuelve a pedir el borrador y la lista tras un cambio. */
  onCambio: () => Promise<void>;
  onBorrar: () => Promise<void>;
}

export default function DetalleBorrador({ borrador: b, catalogo, onCambio, onBorrar }: Props) {
  const [confirmando, setConfirmando] = useState(false);
  const [error, setError] = useState("");

  async function borrar() {
    setError("");
    try {
      await onBorrar();
    } catch (causa) {
      setError((causa as Error).message);
      setConfirmando(false);
    }
  }

  return (
    <div className="resultado">
      <header className="resultado__cabecera">
        <h2>{b.nombre}</h2>
        {!b.es_ejemplo &&
          (confirmando ? (
            <span className="acciones">
              <span>¿Borrar este borrador y sus filas?</span>
              <button type="button" className="boton boton--peligro boton--pequeno" onClick={() => void borrar()}>
                Sí, borrar
              </button>
              <button type="button" className="boton boton--secundario boton--pequeno" onClick={() => setConfirmando(false)}>
                Cancelar
              </button>
            </span>
          ) : (
            <button type="button" className="boton boton--peligro boton--pequeno" onClick={() => setConfirmando(true)}>
              Borrar borrador
            </button>
          ))}
      </header>
      {error && (
        <Aviso tipo="error">{error}</Aviso>
      )}
      {b.es_ejemplo && (
        <Aviso tipo="info">
          <p>
            Este borrador es un ejemplo y no se puede modificar. Cree un borrador nuevo para registrar filas. Sí puede
            procesarlo y descargarlo.
          </p>
        </Aviso>
      )}

      {b.filas.length === 0 ? (
        <p className="tenue">Este borrador todavía no tiene filas.</p>
      ) : (
        <TablaFilas
          filas={b.filas}
          soloLectura={b.es_ejemplo}
          onEditar={async (filaId, fila) => {
            await api.editarFila(b.id, filaId, fila);
            await onCambio();
          }}
          onBorrar={async (filaId) => {
            await api.borrarFila(b.id, filaId);
            await onCambio();
          }}
        />
      )}

      {!b.es_ejemplo && (
        <FilaNueva
          catalogo={catalogo}
          recientes={[...b.filas].sort((x, y) => y.id - x.id).map((f) => f.codigo)}
          onAgregar={async (fila) => {
            await api.agregarFila(b.id, fila);
            await onCambio();
          }}
        />
      )}

      <Subtotales filas={b.filas} />
      <div>
        <BotonDescarga texto="Descargar Excel" obtener={() => api.excelBorrador(b.id)} />
      </div>
      <ProcesarBorrador borradorId={b.id} />
    </div>
  );
}
