import Aviso from "../componentes/Aviso";
import { useCallback, useEffect, useRef, useState } from "react";
import * as api from "../api";
import DetalleBorrador from "../componentes/DetalleBorrador";
import ListaBorradores from "../componentes/ListaBorradores";
import type { Borrador, BorradorResumen, PartidaCatalogo } from "../tipos";

export default function Registrar() {
  const [catalogo, setCatalogo] = useState<PartidaCatalogo[]>([]);
  const [borradores, setBorradores] = useState<BorradorResumen[]>();
  const [seleccionado, setSeleccionado] = useState<number>();
  const [detalle, setDetalle] = useState<Borrador>();
  // Cada fallo por separado: cambiar de borrador no debe borrar los errores de carga.
  const [errorCatalogo, setErrorCatalogo] = useState("");
  const [errorLista, setErrorLista] = useState("");
  const [errorDetalle, setErrorDetalle] = useState("");
  const actual = useRef<number>(); // descarta respuestas de un borrador que ya no está elegido

  const elegir = useCallback((id: number | undefined) => {
    actual.current = id;
    setSeleccionado(id);
    setErrorDetalle("");
  }, []);

  const cargarDetalle = useCallback(async (id: number) => {
    try {
      const b = await api.borrador(id);
      if (actual.current !== id) return;
      setDetalle(b);
      setErrorDetalle("");
    } catch (causa) {
      if (actual.current === id) setErrorDetalle((causa as Error).message);
    }
  }, []);

  const cargarLista = useCallback(async () => {
    try {
      const lista = await api.borradores();
      setBorradores(lista);
      setErrorLista("");
      return lista;
    } catch (causa) {
      setErrorLista((causa as Error).message);
      return [];
    }
  }, []);

  useEffect(() => {
    api.catalogo().then(setCatalogo, (causa: Error) => setErrorCatalogo(causa.message));
    void cargarLista().then((lista) => actual.current ?? elegir(lista[0]?.id));
  }, [cargarLista, elegir]);

  useEffect(() => {
    if (seleccionado !== undefined) void cargarDetalle(seleccionado);
  }, [seleccionado, cargarDetalle]);

  // Sin conexión fallan varias peticiones a la vez: el mismo mensaje se muestra una sola vez.
  const errores = [...new Set([errorLista, errorCatalogo, errorDetalle].filter(Boolean))];

  return (
    <>
      <h1 className="titulo-pagina">Registrar metrado</h1>
      {errores.length > 0 && (
        <Aviso tipo="error">
          {errores.map((e) => (
            <p key={e}>{e}</p>
          ))}
        </Aviso>
      )}
      {!borradores && !errorLista && <p role="status">Cargando los borradores…</p>}
      {borradores && (
        <div className="registro">
          <ListaBorradores
            borradores={borradores}
            seleccionado={seleccionado}
            onElegir={elegir}
            onCrear={async (nombre) => {
              const creado = await api.crearBorrador(nombre);
              await cargarLista();
              elegir(creado.id);
            }}
          />
          {detalle && detalle.id === seleccionado ? (
            <DetalleBorrador
              key={detalle.id}
              borrador={detalle}
              catalogo={catalogo}
              onCambio={async () => {
                await Promise.all([cargarDetalle(detalle.id), cargarLista()]);
              }}
              onBorrar={async () => {
                await api.borrarBorrador(detalle.id);
                const lista = await cargarLista();
                elegir(lista[0]?.id);
              }}
            />
          ) : (
            <p className="tenue">
              {seleccionado === undefined ? "Cree un borrador para empezar a registrar." : "Cargando el borrador…"}
            </p>
          )}
        </div>
      )}
    </>
  );
}
