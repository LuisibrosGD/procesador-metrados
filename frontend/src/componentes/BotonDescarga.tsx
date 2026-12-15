import { useState } from "react";
import * as api from "../api";

interface Props {
  texto: string;
  obtener: () => Promise<api.Excel>;
  etiqueta?: string;
  className?: string;
}

/** Pide un Excel a la API y lo guarda; muestra el error si falla. */
export default function BotonDescarga({ texto, obtener, etiqueta, className = "boton boton--primario" }: Props) {
  const [ocupado, setOcupado] = useState(false);
  const [error, setError] = useState("");

  async function bajar() {
    setOcupado(true);
    setError("");
    try {
      const { blob, nombre } = await obtener();
      api.descargar(blob, nombre);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setOcupado(false);
    }
  }

  return (
    <span className="descarga">
      <button type="button" className={className} aria-label={etiqueta} disabled={ocupado} onClick={bajar}>
        {texto}
      </button>
      {error && (
        <span className="texto-error" role="alert">
          {error}
        </span>
      )}
    </span>
  );
}
