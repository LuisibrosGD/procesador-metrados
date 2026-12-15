/** Trazos de 24×24, con el mismo estilo de línea que los iconos del menú lateral. */
export const ICONOS = {
  ver: "M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12zM12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z",
  descargar: "M12 4v11m0 0-4.5-4.5M12 15l4.5-4.5M4 17v3h16v-3",
  borrar: "M4 7h16M10 7V4h4v3M6 7l1 13h10l1-13M10 11v6M14 11v6",
  cerrar: "M6 6l12 12M18 6 6 18",
} as const;

export default function Icono({ d }: { d: string }) {
  return (
    <svg className="icono" viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path d={d} />
    </svg>
  );
}
