import { useState, type FormEvent } from "react";
import * as api from "../api";
import { problemaPrecios } from "../archivos";
import SelectorVersion from "../componentes/SelectorVersion";
import VistaResultado from "../componentes/VistaResultado";
import ZonaArchivos from "../componentes/ZonaArchivos";
import { useVersiones } from "../hooks/useVersiones";
import type { Resultado } from "../tipos";

export default function Procesar() {
  const { versiones, error: errorVersiones, recargar } = useVersiones();
  const [archivos, setArchivos] = useState<File[]>([]);
  const [preciosPropios, setPreciosPropios] = useState(false);
  const [precios, setPrecios] = useState<File>();
  const [nombre, setNombre] = useState("");
  const [compararCon, setCompararCon] = useState<number>();
  const [procesando, setProcesando] = useState(false);
  const [error, setError] = useState("");
  const [resultado, setResultado] = useState<Resultado>();

  const avisoPrecios = preciosPropios && precios ? problemaPrecios(precios) : "";

  async function ejecutar(accion: () => Promise<Resultado>) {
    setProcesando(true);
    setError("");
    setResultado(undefined);
    try {
      setResultado(await accion());
      recargar();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setProcesando(false);
    }
  }

  function enviar(e: FormEvent) {
    e.preventDefault();
    const limpio = nombre.trim();
    if (!limpio) return setError("El nombre de la versión es obligatorio");
    if (!archivos.length) return setError("Suba al menos un archivo de metrados");
    if (preciosPropios && !precios) {
      return setError("Suba su lista de precios (.xlsx) o elija usar la de ejemplo");
    }
    if (avisoPrecios) return setError(avisoPrecios);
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

      {procesando && (
        <div className="aviso aviso--espera" role="status">
          <span className="girando" aria-hidden="true" />
          <p>Procesando los archivos…</p>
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
