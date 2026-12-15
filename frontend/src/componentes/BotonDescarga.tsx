import { useState, type ReactNode } from "react";
import * as api from "../api";

interface Props {
  /** Contenido visible del botón: un texto o un icono. */
  texto: ReactNode;
  obtener: () => Promise<api.Excel>;
  etiqueta?: string;
  className?: string;
  /** Texto de ayuda al pasar el mouse (útil en botones con solo icono). */
  titulo?: string;
}

/** Pide un Excel a la API y lo guarda; muestra el error si falla. */
export default function BotonDescarga({ texto, obtener, etiqueta, className = "boton boton--primario", titulo }: Props) {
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
      <button type="button" className={className} aria-label={etiqueta} title={titulo} disabled={ocupado} onClick={bajar}>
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
