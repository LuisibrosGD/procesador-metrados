import type { ReactNode } from "react";
import { NavLink } from "react-router-dom";

const SECCIONES = [
  { ruta: "/procesar", nombre: "Procesar", icono: "M12 16V4m0 0L7 9m5-5 5 5M4 17v3h16v-3" },
  { ruta: "/registrar", nombre: "Registrar metrado", icono: "M4 20h4L19 9l-4-4L4 16zM13 7l4 4" },
  { ruta: "/historial", nombre: "Historial", icono: "M12 7v5l3 2M3 12a9 9 0 1 0 3-6.7M3 4v4h4" },
];

export default function Layout({ children }: { children: ReactNode }) {
  return (
    <div className="marco">
      <header className="lateral">
        <div className="rotulo">
          <p className="rotulo__titulo">Procesador de Metrados</p>
          <p className="rotulo__proyecto">Edificio Multifamiliar Demo</p>
        </div>
        <nav className="menu" aria-label="Secciones">
          {SECCIONES.map((s) => (
            <NavLink key={s.ruta} to={s.ruta} className="menu__enlace">
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <path d={s.icono} />
              </svg>
              {s.nombre}
            </NavLink>
          ))}
        </nav>
      </header>
      <div className="cuerpo">
        <main className="principal">{children}</main>
        <footer className="pie">Datos ficticios — proyecto de portafolio</footer>
      </div>
    </div>
  );
}
