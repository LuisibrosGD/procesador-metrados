import Aviso from "./Aviso";
import { useState, type KeyboardEvent } from "react";
import { medida, numero } from "../formato";
import { medidasDe } from "../medidas";
import type { FilaEntrada, FilaRegistro, Medida } from "../tipos";
import { entrada, ETIQUETAS, type Textos } from "./camposFila";

const MEDIDAS: Medida[] = ["largo", "ancho", "alto", "cantidad"];

const aTextos = (f: FilaRegistro): Textos => ({
  elemento: f.elemento,
  veces: String(f.veces),
  ...Object.fromEntries(MEDIDAS.map((m) => [m, f[m] === null ? "" : String(f[m])])),
});

interface Props {
  filas: FilaRegistro[];
  soloLectura: boolean;
  onEditar: (filaId: number, fila: FilaEntrada) => Promise<void>;
  onBorrar: (filaId: number) => Promise<void>;
}

export default function TablaFilas({ filas, soloLectura, onEditar, onBorrar }: Props) {
  const [edicion, setEdicion] = useState<{ id: number; textos: Textos }>();
  const [error, setError] = useState("");
  const [ocupado, setOcupado] = useState(false);

  async function intentar(accion: () => Promise<void>) {
    setOcupado(true);
    setError("");
    try {
      await accion();
      setEdicion(undefined);
    } catch (causa) {
      setError((causa as Error).message);
    } finally {
      setOcupado(false);
    }
  }

  const cancelar = () => {
    setEdicion(undefined);
    setError("");
  };
  const guardar = (f: FilaRegistro) =>
    void intentar(() => onEditar(f.id, entrada(f.codigo, f.unidad, edicion!.textos)));

  function campo(nombre: keyof Textos, etiqueta: string, f: FilaRegistro) {
    const esTexto = nombre === "elemento";
    return (
      <input
        aria-label={etiqueta}
        // que se lea entero lo que se está cambiando; la tabla se desplaza mientras se edita
        className={esTexto ? "edicion-texto" : "edicion-numero"}
        size={esTexto ? Math.min(48, Math.max(16, (edicion!.textos.elemento?.length ?? 0) + 2)) : undefined}
        type={nombre === "elemento" ? "text" : "number"}
        min="0"
        step="any"
        maxLength={200}
        autoFocus={nombre === "elemento"}
        value={edicion!.textos[nombre] ?? ""}
        onChange={(e) => setEdicion({ id: f.id, textos: { ...edicion!.textos, [nombre]: e.target.value } })}
        onKeyDown={(e: KeyboardEvent) => {
          if (e.key === "Enter") guardar(f);
          if (e.key === "Escape") cancelar();
        }}
      />
    );
  }

  return (
    <div className="bloque">
      <div className="tabla-marco">
        <table className="tabla tabla--registro" aria-label="Filas del borrador">
          <thead>
            <tr>
              <th>Especialidad</th>
              <th>Código</th>
              <th>Descripción</th>
              <th>Elemento</th>
              <th className="num">Veces</th>
              <th className="num">Largo</th>
              <th className="num">Ancho</th>
              <th className="num">Alto</th>
              <th className="num">Cantidad</th>
              <th className="num">Parcial</th>
              <th>Unidad</th>
              {!soloLectura && <th>Acciones</th>}
            </tr>
          </thead>
          <tbody>
            {filas.map((f) => {
              const editando = edicion?.id === f.id;
              const pide = medidasDe(f.unidad);
              return (
                <tr key={f.id}>
                  <td>{f.especialidad}</td>
                  <td>{f.codigo}</td>
                  <td>{f.descripcion ?? <span className="tenue">(partida fuera del catálogo)</span>}</td>
                  <td>{editando ? campo("elemento", "Elemento", f) : f.elemento}</td>
                  <td className="num">{editando ? campo("veces", "Veces", f) : medida(f.veces)}</td>
                  {MEDIDAS.map((m) => (
                    <td key={m} className="num">
                      {editando ? pide.includes(m) && campo(m, ETIQUETAS[m], f) : medida(f[m])}
                    </td>
                  ))}
                  <td className="num">{numero(f.parcial)}</td>
                  <td>{f.unidad}</td>
                  {!soloLectura && (
                    <td>
                      <span className="acciones acciones--fila">
                        {editando ? (
                          <>
                            <button
                              type="button"
                              className="boton boton--primario boton--pequeno"
                              disabled={ocupado}
                              onClick={() => guardar(f)}
                            >
                              Guardar
                            </button>
                            <button type="button" className="boton boton--secundario boton--pequeno" onClick={cancelar}>
                              Cancelar
                            </button>
                          </>
                        ) : (
                          <>
                            {f.unidad !== null && (
                              <button
                                type="button"
                                className="boton boton--secundario boton--pequeno"
                                aria-label={`Editar ${f.elemento}`}
                                onClick={() => {
                                  setError("");
                                  setEdicion({ id: f.id, textos: aTextos(f) });
                                }}
                              >
                                Editar
                              </button>
                            )}
                            <button
                              type="button"
                              className="boton boton--peligro boton--pequeno"
                              aria-label={`Borrar ${f.elemento}`}
                              disabled={ocupado}
                              onClick={() => void intentar(() => onBorrar(f.id))}
                            >
                              Borrar
                            </button>
                          </>
                        )}
                      </span>
                    </td>
                  )}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      {error && (
        <Aviso tipo="error">{error}</Aviso>
      )}
    </div>
  );
}
