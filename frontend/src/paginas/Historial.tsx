import Aviso from "../componentes/Aviso";
import { useEffect, useRef, useState } from "react";
import * as api from "../api";
import BotonDescarga from "../componentes/BotonDescarga";
import Icono, { ICONOS } from "../componentes/Icono";
import SelectorVersion from "../componentes/SelectorVersion";
import TablaComparacion from "../componentes/TablaComparacion";
import Ventana from "../componentes/Ventana";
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
  const [viendo, setViendo] = useState<Version>();
  const [porBorrar, setPorBorrar] = useState<Version>();
  const [aviso, setAviso] = useState("");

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
                  <span className="acciones acciones--iconos">
                    <button
                      type="button"
                      className="boton-icono"
                      aria-label={`Ver ${v.nombre}`}
                      title="Ver detalle"
                      onClick={() => setViendo(v)}
                    >
                      <Icono d={ICONOS.ver} />
                    </button>
                    <BotonDescarga
                      texto={<Icono d={ICONOS.descargar} />}
                      etiqueta={`Excel de ${v.nombre}`}
                      titulo="Descargar Excel"
                      className="boton-icono"
                      obtener={() => api.excelVersion(v.id)}
                    />
                    {!v.es_ejemplo && (
                      <button
                        type="button"
                        className="boton-icono boton-icono--peligro"
                        aria-label={`Borrar ${v.nombre}`}
                        title="Borrar"
                        onClick={() => {
                          setAviso("");
                          setPorBorrar(v);
                        }}
                      >
                        <Icono d={ICONOS.borrar} />
                      </button>
                    )}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {versiones.length > 1 && <Comparador key={versiones.map((v) => v.id).join(",")} versiones={versiones} />}

      {viendo && <VentanaDetalle version={viendo} onCerrar={() => setViendo(undefined)} />}
      {porBorrar && (
        <VentanaBorrar
          version={porBorrar}
          onCerrar={() => setPorBorrar(undefined)}
          onBorrada={() => {
            setPorBorrar(undefined);
            setAviso(`Se borró «${porBorrar.nombre}»`);
            onBorrada();
          }}
        />
      )}
    </>
  );
}

/** Ventana grande con el resumen, presupuesto, observaciones y comparación de una versión. */
function VentanaDetalle({ version, onCerrar }: { version: Version; onCerrar: () => void }) {
  const [detalle, setDetalle] = useState<Resultado>();
  const [error, setError] = useState("");

  useEffect(() => {
    let vigente = true; // descarta la respuesta si la ventana se cerró antes
    api.version(version.id).then(
      (r) => vigente && setDetalle(r),
      (e: Error) => vigente && setError(e.message),
    );
    return () => {
      vigente = false;
    };
  }, [version.id]);

  return (
    <Ventana titulo={`Detalle: ${version.nombre}`} tamano="grande" onCerrar={onCerrar}>
      <div className="ventana__cuerpo">
        {error && <Aviso tipo="error">{error}</Aviso>}
        {!detalle && !error && <p role="status">Cargando la versión…</p>}
        {detalle && <VistaResultado resultado={detalle} />}
      </div>
    </Ventana>
  );
}

/** Ventana chica que confirma el borrado de una versión. */
function VentanaBorrar({
  version,
  onCerrar,
  onBorrada,
}: {
  version: Version;
  onCerrar: () => void;
  onBorrada: () => void;
}) {
  const [borrando, setBorrando] = useState(false);
  const [error, setError] = useState("");

  async function borrar() {
    setBorrando(true);
    setError("");
    try {
      await api.borrarVersion(version.id);
      onBorrada();
    } catch (e) {
      setError((e as Error).message);
      setBorrando(false);
    }
  }

  return (
    <Ventana titulo="Borrar versión" tamano="chica" onCerrar={onCerrar}>
      <p>
        ¿Borrar <strong>«{version.nombre}»</strong>? Se borrarán su presupuesto y sus observaciones. Esta acción no se
        puede deshacer.
      </p>
      {error && <Aviso tipo="error">{error}</Aviso>}
      <div className="ventana__pie">
        <button
          type="button"
          className="boton boton--secundario"
          data-foco-inicial
          disabled={borrando}
          onClick={onCerrar}
        >
          Cancelar
        </button>
        <button type="button" className="boton boton--peligro" disabled={borrando} onClick={() => void borrar()}>
          {borrando ? "Borrando…" : "Sí, borrar"}
        </button>
      </div>
    </Ventana>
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
