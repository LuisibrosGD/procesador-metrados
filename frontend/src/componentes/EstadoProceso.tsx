import type { useProceso } from "../hooks/useProceso";
import Aviso from "./Aviso";
import VistaResultado from "./VistaResultado";

interface Props {
  proceso: ReturnType<typeof useProceso>;
  espera: string;
}

export default function EstadoProceso({ proceso: { procesando, error, resultado }, espera }: Props) {
  return (
    <>
      {procesando && <Aviso tipo="espera">{espera}</Aviso>}
      {error && <Aviso tipo="error">{error}</Aviso>}
      {resultado && <VistaResultado key={resultado.id} resultado={resultado} />}
    </>
  );
}
