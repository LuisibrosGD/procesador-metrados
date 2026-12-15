import { useState, type FormEvent } from "react";
import * as api from "../api";
import { problemaPrecios } from "../archivos";
import EstadoProceso from "../componentes/EstadoProceso";
import SelectorVersion from "../componentes/SelectorVersion";
import ZonaArchivos from "../componentes/ZonaArchivos";
import { useProceso } from "../hooks/useProceso";
import { useVersiones } from "../hooks/useVersiones";

export default function Procesar() {
  const { versiones, error: errorVersiones, recargar } = useVersiones();
  const [archivos, setArchivos] = useState<File[]>([]);
  const [preciosPropios, setPreciosPropios] = useState(false);
  const [precios, setPrecios] = useState<File>();
  const [nombre, setNombre] = useState("");
  const [compararCon, setCompararCon] = useState<number>();
  const proceso = useProceso(recargar);
  const { procesando, ejecutar, fallar } = proceso;

  const avisoPrecios = preciosPropios && precios ? problemaPrecios(precios) : "";

  function enviar(e: FormEvent) {
    e.preventDefault();
    const limpio = nombre.trim();
    if (!limpio) return fallar("El nombre de la versión es obligatorio");
    if (!archivos.length) return fallar("Suba al menos un archivo de metrados");
    if (preciosPropios && !precios) {
      return fallar("Suba su lista de precios (.xlsx) o elija usar la de ejemplo");
    }
    if (avisoPrecios) return fallar(avisoPrecios);
    void ejecutar(() =>
      api.procesar({ archivos, nombre: limpio, precios: preciosPropios ? precios : undefined, compararCon }),
    );
  }

  return (
    <>
      <h1 className="titulo-pagina">Procesar metrados</h1>

      <div className="panel panel--destacado">
        <div>
          <h2 className="panel__titulo">Probar con archivos de ejemplo</h2>
          <p className="tenue">Procesa los metrados ficticios de la revisión B y los compara con la revisión A.</p>
        </div>
        <button
          type="button"
          className="boton boton--primario"
          disabled={procesando}
          onClick={() => void ejecutar(api.procesarEjemplo)}
        >
          Probar con archivos de ejemplo
        </button>
      </div>

      <form className="panel bloque" onSubmit={enviar} noValidate>
        <h2 className="panel__titulo">O suba sus propios archivos</h2>
        <ZonaArchivos archivos={archivos} onCambio={setArchivos} />

        <fieldset className="opciones">
          <legend>Lista de precios</legend>
          <label className="opcion">
            <input type="radio" name="precios" checked={!preciosPropios} onChange={() => {
              setPreciosPropios(false);
              setPrecios(undefined);
            }} />
            Usar la de ejemplo
          </label>
          <label className="opcion">
            <input type="radio" name="precios" checked={preciosPropios} onChange={() => setPreciosPropios(true)} />
            Subir mi Excel
          </label>
        </fieldset>
        {preciosPropios && (
          <label className="campo">
            Archivo de precios (.xlsx)
            <input
              type="file"
              accept=".xlsx"
              aria-invalid={Boolean(avisoPrecios)}
              onChange={(e) => setPrecios(e.target.files?.[0])}
            />
          </label>
        )}
        {avisoPrecios && (
          <p className="texto-error" role="alert">
            {avisoPrecios}
          </p>
        )}

        <div className="campos">
          <label className="campo">
            Nombre de la versión
            <input
              type="text"
              required
              maxLength={120}
              placeholder="Entrega 3 – planos rev. C"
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

        {errorVersiones && <p className="texto-error">{errorVersiones}</p>}
        <div>
          <button type="submit" className="boton boton--primario" disabled={procesando}>
            Procesar
          </button>
        </div>
      </form>

      <EstadoProceso proceso={proceso} espera="Procesando los archivos…" />
    </>
  );
}
