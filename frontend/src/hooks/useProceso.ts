import { useState } from "react";
import type { Resultado } from "../tipos";

/** Estado de un envío que procesa metrados: en curso, error o resultado. */
export function useProceso(alTerminar: () => void) {
  const [procesando, setProcesando] = useState(false);
  const [error, setError] = useState("");
  const [resultado, setResultado] = useState<Resultado>();

  async function ejecutar(accion: () => Promise<Resultado>) {
    setProcesando(true);
    setError("");
    setResultado(undefined);
    try {
      setResultado(await accion());
      alTerminar();
    } catch (causa) {
      setError((causa as Error).message);
    } finally {
      setProcesando(false);
    }
  }

  /** `fallar` muestra un problema del formulario sin llamar a la API. */
  return { procesando, error, resultado, ejecutar, fallar: setError };
}
