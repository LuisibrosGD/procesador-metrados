import type { ReactNode } from "react";

const ROL = { error: "alert", espera: "status", info: undefined } as const;

interface Props {
  tipo: keyof typeof ROL;
  /** Un texto suelto se envuelve en un párrafo. */
  children: ReactNode;
}

/** Recuadro de error, espera o información, con el rol que anuncian los lectores de pantalla. */
export default function Aviso({ tipo, children }: Props) {
  return (
    <div className={`aviso aviso--${tipo}`} role={ROL[tipo]}>
      {tipo === "espera" && <span className="girando" aria-hidden="true" />}
      {typeof children === "string" ? <p>{children}</p> : children}
    </div>
  );
}
