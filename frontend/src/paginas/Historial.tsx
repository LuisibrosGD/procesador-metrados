import { useCallback, useRef, useState } from "react";
import * as api from "../api";
import BotonDescarga from "../componentes/BotonDescarga";
import SelectorVersion from "../componentes/SelectorVersion";
import TablaComparacion from "../componentes/TablaComparacion";
import VistaResultado from "../componentes/VistaResultado";
import { fecha, soles } from "../formato";
import { useVersiones } from "../hooks/useVersiones";
import type { Comparacion, Resultado, Version } from "../tipos";

const EJEMPLO_A = "Entrega 1 – planos rev. A";
const EJEMPLO_B = "Entrega 2 – planos rev. B";

export default function Historial() {
  const { versiones, error } = useVersiones();

  return (
    <>
      <h1 className="titulo-pagina">Historial de versiones</h1>
      {error && (
        <div className="aviso aviso--error" role="alert">
          <p>{error}</p>
        </div>
      )}
      {!versiones && !error && <p role="status">Cargando el historial…</p>}
      {versiones && versiones.length === 0 && <p>Todavía no hay versiones guardadas.</p>}
      {versiones && versiones.length > 0 && <Contenido versiones={versiones} />}
    </>
  );
}

function Contenido({ versiones }: { versiones: Version[] }) {
  const [detalle, setDetalle] = useState<Resultado>();
  const [errorDetalle, setErrorDetalle] = useState("");
  const pedido = useRef(0); // descarta respuestas de clics anteriores

  // Estable entre renders, para desplazarse solo cuando aparece una versión.
  const mostrar = useCallback((nodo: HTMLDivElement | null) => nodo?.scrollIntoView?.({ block: "start" }), []);

  async function ver(id: number) {
    const turno = ++pedido.current;
    setErrorDetalle("");
    setDetalle(undefined);
    try {
      const resultado = await api.version(id);
      if (turno === pedido.current) setDetalle(resultado);
    } catch (e) {
      if (turno === pedido.current) setErrorDetalle((e as Error).message);
    }
  }

  return (
    <>
      <div className="tabla-marco">
        <table className="tabla">
          <thead>
            <tr>
              <th>Nombre</th>
              <th>Fecha</th>
              <th className="num">Partidas</th>
              <th className="num">Costo directo</th>
              <th>Acciones</th>
            </tr>
          </thead>
          <tbody>
            {versiones.map((v) => (
              <tr key={v.id}>
                <td>
                  {v.nombre}
                  {v.es_ejemplo && <span className="insignia insignia--info insignia--junto">Ejemplo</span>}
                </td>
                <td>{fecha(v.fecha)}</td>
                <td className="num">{v.n_partidas}</td>
                <td className="num">{soles(v.costo_total)}</td>
                <td>
                  <span className="acciones">
                    <button
                      type="button"
                      className="boton boton--secundario boton--pequeno"
                      aria-label={`Ver ${v.nombre}`}
                      onClick={() => void ver(v.id)}
                    >
                      Ver
                    </button>
                    <BotonDescarga
                      texto="Excel"
                      etiqueta={`Excel de ${v.nombre}`}
                      className="boton boton--secundario boton--pequeno"
                      obtener={() => api.excelVersion(v.id)}
                    />
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {versiones.length > 1 && <Comparador versiones={versiones} />}

      {errorDetalle && (
        <div className="aviso aviso--error" role="alert">
          <p>{errorDetalle}</p>
        </div>
      )}
      {detalle && (
        <div ref={mostrar} key={detalle.id}>
          <VistaResultado resultado={detalle} />
        </div>
      )}
    </>
  );
}

function Comparador({ versiones }: { versiones: Version[] }) {
  const ejemplo = (nombre: string) => versiones.find((v) => v.es_ejemplo && v.nombre === nombre)?.id;
  const [a, setA] = useState(() => ejemplo(EJEMPLO_A) ?? versiones[1].id);
  const [b, setB] = useState(() => ejemplo(EJEMPLO_B) ?? versiones[0].id);
  const [comparacion, setComparacion] = useState<Comparacion>();
  const [error, setError] = useState("");
  const [ocupado, setOcupado] = useState(false);
  const pedido = useRef(0);

  // Al cambiar la selección, lo mostrado deja de corresponder.
  function elegir(cambiar: (id: number) => void, id: number | undefined) {
    if (id === undefined) return;
    cambiar(id);
    pedido.current++;
    setComparacion(undefined);
    setError("");
    setOcupado(false);
  }

  async function comparar() {
    if (a === b) return setError("Elija dos versiones distintas");
    const turno = ++pedido.current;
    setError("");
    setOcupado(true);
    try {
      const respuesta = await api.comparar(a, b);
      if (turno === pedido.current) setComparacion(respuesta);
    } catch (e) {
      if (turno === pedido.current) setError((e as Error).message);
    } finally {
      if (turno === pedido.current) setOcupado(false);
    }
  }

  return (
    <section className="panel bloque">
      <h2 className="panel__titulo">Comparar versiones</h2>
      <div className="campos">
        <SelectorVersion etiqueta="Versión A (anterior)" versiones={versiones} valor={a} onCambio={(id) => elegir(setA, id)} />
        <SelectorVersion etiqueta="Versión B (nueva)" versiones={versiones} valor={b} onCambio={(id) => elegir(setB, id)} />
      </div>
      <div className="acciones">
        <button type="button" className="boton boton--primario" disabled={ocupado} onClick={() => void comparar()}>
          Comparar
        </button>
        {a !== b && (
          <BotonDescarga
            key={`${a}-${b}`}
            texto="Excel de comparación"
            className="boton boton--secundario"
            obtener={() => api.compararExcel(a, b)}
          />
        )}
      </div>
      {error && (
        <div className="aviso aviso--error" role="alert">
          <p>{error}</p>
        </div>
      )}
      {comparacion && <TablaComparacion comparacion={comparacion} />}
    </section>
  );
}
