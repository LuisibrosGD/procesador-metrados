import Aviso from "./Aviso";
import { useState, type DragEvent } from "react";
import { MAX_ARCHIVOS, problemaMetrado } from "../archivos";
import { numero } from "../formato";

interface Props {
  archivos: File[];
  onCambio: (archivos: File[]) => void;
}

/** Elige o arrastra metrados y avisa, antes de enviar, de los que la API rechazaría. */
export default function ZonaArchivos({ archivos, onCambio }: Props) {
  const [avisos, setAvisos] = useState<string[]>([]);
  const [activa, setActiva] = useState(false);

  function agregar(nuevos: File[]) {
    const problemas: string[] = [];
    const elegidos = [...archivos];
    let sobran = false;
    for (const f of nuevos) {
      const problema = problemaMetrado(f);
      if (problema) {
        problemas.push(problema);
      } else if (elegidos.some((e) => e.name === f.name && e.size === f.size)) {
        continue;
      } else if (elegidos.length >= MAX_ARCHIVOS) {
        sobran = true;
      } else {
        elegidos.push(f);
      }
    }
    if (sobran) problemas.push(`Se permiten como máximo ${MAX_ARCHIVOS} archivos`);
    setAvisos(problemas);
    onCambio(elegidos);
  }

  function soltar(e: DragEvent) {
    e.preventDefault();
    setActiva(false);
    agregar(Array.from(e.dataTransfer.files));
  }

  return (
    <div className="bloque">
      <label
        data-testid="zona-archivos"
        className={`zona-archivos${activa ? " zona-archivos--activa" : ""}`}
        onDragOver={(e) => {
          e.preventDefault();
          setActiva(true);
        }}
        onDragLeave={() => setActiva(false)}
        onDrop={soltar}
      >
        <strong>Arrastre aquí sus metrados o haga clic para elegirlos</strong>
        <span className="tenue">Excel (.xlsx) o PDF · hasta 10 archivos de 5 MB</span>
        <input
          type="file"
          className="solo-lectores"
          multiple
          accept=".xlsx,.pdf"
          onChange={(e) => {
            agregar(Array.from(e.target.files ?? []));
            e.target.value = ""; // permite volver a elegir el mismo archivo
          }}
        />
      </label>
      {avisos.length > 0 && (
        <Aviso tipo="error">
          <ul className="lista-simple">
            {avisos.map((a) => (
              <li key={a}>{a}</li>
            ))}
          </ul>
        </Aviso>
      )}
      {archivos.length > 0 && (
        <ul className="lista-archivos" aria-label="Archivos elegidos">
          {archivos.map((f) => (
            <li key={`${f.name}|${f.size}`}>
              <span>
                {f.name} <span className="tenue">{numero(f.size / 1024, 0)} KB</span>
              </span>
              <button
                type="button"
                className="boton boton--secundario boton--pequeno"
                aria-label={`Quitar ${f.name}`}
                onClick={() => {
                  setAvisos([]);
                  onCambio(archivos.filter((e) => e !== f));
                }}
              >
                Quitar
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
