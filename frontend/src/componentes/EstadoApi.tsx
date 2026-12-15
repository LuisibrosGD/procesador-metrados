import Aviso from "./Aviso";
import { useEffect, useState, type ReactNode } from "react";
import * as api from "../api";

type Estado = { tipo: "conectando" } | { tipo: "lista" } | { tipo: "error"; mensaje: string };

/** Muestra las páginas solo cuando la API responde; el plan gratuito tarda en despertar. */
export default function EstadoApi({ children }: { children: ReactNode }) {
  const [estado, setEstado] = useState<Estado>({ tipo: "conectando" });
  const [intento, setIntento] = useState(0);

  useEffect(() => {
    const control = new AbortController();
    const { signal } = control;
    setEstado({ tipo: "conectando" });
    api.esperarApi({ signal }).then(
      () => signal.aborted || setEstado({ tipo: "lista" }),
      (error: Error) => signal.aborted || setEstado({ tipo: "error", mensaje: error.message }),
    );
    return () => control.abort();
  }, [intento]);

  if (estado.tipo === "lista") return children;

  if (estado.tipo === "error") {
    return (
      <Aviso tipo="error">
        <p>{estado.mensaje}</p>
        <button type="button" className="boton boton--secundario" onClick={() => setIntento(intento + 1)}>
          Reintentar
        </button>
      </Aviso>
    );
  }

  return (
    <Aviso tipo="espera">
      <div>
        <p>
          <strong>Conectando con el servidor…</strong>
        </p>
        <p>El servidor gratuito puede tardar hasta dos minutos en despertar.</p>
      </div>
    </Aviso>
  );
}
