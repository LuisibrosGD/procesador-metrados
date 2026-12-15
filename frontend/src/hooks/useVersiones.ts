import { useCallback, useEffect, useState } from "react";
import * as api from "../api";
import type { Version } from "../tipos";

/** Historial de versiones; `recargar` lo vuelve a pedir. `null` mientras llega la primera vez. */
export function useVersiones() {
  const [versiones, setVersiones] = useState<Version[] | null>(null);
  const [error, setError] = useState("");

  const recargar = useCallback(() => {
    api.versiones().then(
      (lista) => {
        setVersiones(lista);
        setError("");
      },
      (e: Error) => setError(e.message),
    );
  }, []);

  useEffect(recargar, [recargar]);
  return { versiones, error, recargar };
}
