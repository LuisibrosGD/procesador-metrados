import { useState, type FormEvent } from "react";
import * as api from "../api";
import { useProceso } from "../hooks/useProceso";
import { useVersiones } from "../hooks/useVersiones";
import EstadoProceso from "./EstadoProceso";
import SelectorVersion from "./SelectorVersion";
import ZonaArchivos from "./ZonaArchivos";

export default function ProcesarBorrador({ borradorId }: { borradorId: number }) {
  const { versiones, error: errorVersiones, recargar } = useVersiones();
  const [nombre, setNombre] = useState("");
  const [compararCon, setCompararCon] = useState<number>();
  const [archivos, setArchivos] = useState<File[]>([]);
  const proceso = useProceso(recargar);
  const { procesando, ejecutar, fallar } = proceso;

  function procesar(e: FormEvent) {
    e.preventDefault();
    const limpio = nombre.trim();
    if (!limpio) return fallar("El nombre de la versión es obligatorio");
    void ejecutar(() => api.procesarBorrador(borradorId, { nombre: limpio, compararCon, archivos }));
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
      <EstadoProceso proceso={proceso} espera="Procesando el metrado…" />
    </>
  );
}
