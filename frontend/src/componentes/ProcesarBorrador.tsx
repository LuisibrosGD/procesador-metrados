import { useState, type FormEvent } from "react";
import * as api from "../api";
import { useVersiones } from "../hooks/useVersiones";
import type { Resultado } from "../tipos";
import SelectorVersion from "./SelectorVersion";
import VistaResultado from "./VistaResultado";
import ZonaArchivos from "./ZonaArchivos";

export default function ProcesarBorrador({ borradorId }: { borradorId: number }) {
  const { versiones, error: errorVersiones, recargar } = useVersiones();
  const [nombre, setNombre] = useState("");
  const [compararCon, setCompararCon] = useState<number>();
  const [archivos, setArchivos] = useState<File[]>([]);
  const [procesando, setProcesando] = useState(false);
  const [error, setError] = useState("");
  const [resultado, setResultado] = useState<Resultado>();

  async function procesar(e: FormEvent) {
    e.preventDefault();
    const limpio = nombre.trim();
    if (!limpio) return setError("El nombre de la versión es obligatorio");
    setProcesando(true);
    setError("");
    setResultado(undefined);
    try {
      setResultado(await api.procesarBorrador(borradorId, { nombre: limpio, compararCon, archivos }));
      recargar();
    } catch (causa) {
      setError((causa as Error).message);
    } finally {
      setProcesando(false);
    }
  }

  return (
    <>
      <form className="panel bloque" aria-label="Procesar este metrado" onSubmit={procesar} noValidate>
        <h3 className="panel__titulo">Procesar este metrado</h3>
        <div className="campos">
          <label className="campo">
            Nombre de la versión
            <input
              type="text"
              maxLength={120}
              placeholder="Entrega 3 – registro manual"
              value={nombre}
              onChange={(e) => setNombre(e.target.value)}
            />
          </label>
          <SelectorVersion
            etiqueta="Comparar con"
            ninguna="Ninguna"
            versiones={versiones ?? []}
            valor={compararCon}
            onCambio={setCompararCon}
          />
        </div>
        <p className="tenue">Opcional: agregue archivos Excel o PDF para sumarlos a las filas.</p>
        <ZonaArchivos archivos={archivos} onCambio={setArchivos} />
        {errorVersiones && <p className="texto-error">{errorVersiones}</p>}
        <div>
          <button type="submit" className="boton boton--primario" disabled={procesando}>
            Procesar este metrado
          </button>
        </div>
      </form>
      {procesando && (
        <div className="aviso aviso--espera" role="status">
          <span className="girando" aria-hidden="true" />
          <p>Procesando el metrado…</p>
        </div>
      )}
      {error && (
        <div className="aviso aviso--error" role="alert">
          <p>{error}</p>
        </div>
      )}
      {resultado && <VistaResultado key={resultado.id} resultado={resultado} />}
    </>
  );
}
