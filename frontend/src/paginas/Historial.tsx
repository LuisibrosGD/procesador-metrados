import Aviso from "../componentes/Aviso";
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
  const { versiones, error, recargar } = useVersiones();

  return (
    <>
      <h1 className="titulo-pagina">Historial de versiones</h1>
      {error && <Aviso tipo="error">{error}</Aviso>}
      {!versiones && !error && <p role="status">Cargando el historial…</p>}
      {versiones && versiones.length === 0 && <p>Todavía no hay versiones guardadas.</p>}
      {versiones && versiones.length > 0 && <Contenido versiones={versiones} onBorrada={recargar} />}
    </>
  );
}

function Contenido({ versiones, onBorrada }: { versiones: Version[]; onBorrada: () => void }) {
  const [detalle, setDetalle] = useState<Resultado>();
  const [errorDetalle, setErrorDetalle] = useState("");
  const [confirmando, setConfirmando] = useState<number>();
  const [borrando, setBorrando] = useState(false);
  const [aviso, setAviso] = useState("");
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

  async function borrar(v: Version) {
    setBorrando(true);
    setErrorDetalle("");
    setAviso("");
    try {
      await api.borrarVersion(v.id);
      if (detalle?.id === v.id) {
        pedido.current++;
        setDetalle(undefined);
      }
      setAviso(`Se borró «${v.nombre}»`);
      onBorrada();
    } catch (e) {
      setErrorDetalle((e as Error).message);
    } finally {
      setConfirmando(undefined);
      setBorrando(false);
    }
  }

  return (
    <>
      {aviso && (
        <p role="status" className="tenue">
          {aviso}
        </p>
      )}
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
                  {confirmando === v.id ? (
                    <span className="acciones">
                      <span>¿Borrar «{v.nombre}»?</span>
                      <button
                        type="button"
                        className="boton boton--peligro boton--pequeno"
                        disabled={borrando}
                        onClick={() => void borrar(v)}
                      >
                        Sí, borrar
                      </button>
                      <button
                        type="button"
                        className="boton boton--secundario boton--pequeno"
                        disabled={borrando}
                        onClick={() => setConfirmando(undefined)}
                      >
                        Cancelar
                      </button>
                    </span>
                  ) : (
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
                      {!v.es_ejemplo && (
                        <button
                          type="button"
                          className="boton boton--peligro boton--pequeno"
                          aria-label={`Borrar ${v.nombre}`}
                          onClick={() => {
                            setAviso("");
                            setConfirmando(v.id);
                          }}
                        >
                          Borrar
                        </button>
                      )}
                    </span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {versiones.length > 1 && <Comparador key={versiones.map((v) => v.id).join(",")} versiones={versiones} />}

      {errorDetalle && <Aviso tipo="error">{errorDetalle}</Aviso>}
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
        <SelectorVersion
          etiqueta="Versión A (anterior)"
          versiones={versiones}
          valor={a}
          onCambio={(id) => elegir(setA, id)}
        />
        <SelectorVersion
          etiqueta="Versión B (nueva)"
          versiones={versiones}
          valor={b}
          onCambio={(id) => elegir(setB, id)}
        />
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
      {error && <Aviso tipo="error">{error}</Aviso>}
      {comparacion && <TablaComparacion comparacion={comparacion} />}
    </section>
  );
}
