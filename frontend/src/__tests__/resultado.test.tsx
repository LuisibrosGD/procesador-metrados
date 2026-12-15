import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import * as api from "../api";
import VistaResultado from "../componentes/VistaResultado";
import { comparacion, resultado } from "./muestras";

const tarjeta = (etiqueta: string) => screen.getByRole("group", { name: etiqueta });
const filas = () => within(screen.getByRole("tabpanel")).getAllByRole("row");

describe("VistaResultado", () => {
  it("muestra la versión y las tres tarjetas", () => {
    render(<VistaResultado resultado={resultado} />);
    expect(screen.getByRole("heading", { name: "Entrega de prueba" })).toBeInTheDocument();
    expect(screen.getByText("14/12/2026 18:40")).toBeInTheDocument();
    expect(tarjeta("Costo directo")).toHaveTextContent("S/ 1,500.00");
    expect(tarjeta("Partidas")).toHaveTextContent("2");
    expect(tarjeta("Errores / advertencias")).toHaveTextContent("1 / 1");
  });

  it("grafica el costo por especialidad en el orden de la API", async () => {
    render(<VistaResultado resultado={resultado} />);
    // El gráfico se carga aparte (Recharts): la primera vez tarda más de 1 s en las pruebas.
    const grafico = await screen.findByRole("img", { name: /Costo por especialidad/ }, { timeout: 4000 });
    expect(grafico).toHaveAccessibleName(
      "Costo por especialidad: Estructuras S/ 1,200.00, Arquitectura S/ 300.00",
    );
    // espacio de no separación: la etiqueta de la barra no se parte en dos líneas
    expect(grafico.textContent).toContain("S/\u00a01,200.00");
  });

  it("al comparar, dibuja dos barras por especialidad: la versión anterior y esta", async () => {
    const extra = {
      ...comparacion.items[1], especialidad: "Instalaciones", codigo: "10.01", estado: "eliminada" as const,
      parcial_anterior: 50, parcial_nuevo: 0, diferencia_soles: -50,
    };
    render(<VistaResultado resultado={{ ...resultado, comparacion: { ...comparacion, items: [...comparacion.items, extra] } }} />);
    const grafico = await screen.findByRole("img", { name: /Costo por especialidad/ }, { timeout: 4000 });
    expect(grafico).toHaveAccessibleName(
      "Costo por especialidad, Entrega 1 – planos rev. A frente a Entrega de prueba: " +
        "Estructuras S/ 800.00 → S/ 1,200.00, Arquitectura S/ 200.00 → S/ 300.00, Instalaciones S/ 50.00 → S/ 0.00",
    );
  });

  it("muestra el presupuesto con su total", () => {
    render(<VistaResultado resultado={resultado} />);
    expect(screen.getByRole("tab", { name: "Presupuesto" })).toHaveAttribute("aria-selected", "true");
    expect(filas()).toHaveLength(4); // encabezado, 2 partidas y total
    expect(filas()[1]).toHaveTextContent("Concreto en zapatas");
    expect(filas()[1]).toHaveTextContent("400.00");
    expect(filas()[2]).toHaveTextContent("sin precio");
    expect(filas()[3]).toHaveTextContent("1,500.00");
  });

  it("lista las observaciones y las filtra por nivel", async () => {
    render(<VistaResultado resultado={resultado} />);
    await userEvent.click(screen.getByRole("tab", { name: "Observaciones (2)" }));
    expect(filas()).toHaveLength(3);
    expect(screen.getByText("Cantidad vacía")).toBeInTheDocument();
    expect(screen.getByText("Unidad corregida")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("checkbox", { name: "advertencia (1)" }));
    expect(screen.queryByText("Unidad corregida")).not.toBeInTheDocument();
    expect(screen.getByText("Cantidad vacía")).toBeInTheDocument();
  });

  it("oculta las informativas hasta que se piden, para no tapar los errores", async () => {
    const info = { archivo: "a.xlsx", ubicacion: "Hoja 1", fila: 2, codigo: "01.01",
      nivel: "info" as const, mensaje: "Unidad normalizada" };
    render(<VistaResultado resultado={{ ...resultado, observaciones: [...resultado.observaciones, info] }} />);
    await userEvent.click(screen.getByRole("tab", { name: "Observaciones (3)" }));
    expect(screen.queryByText("Unidad normalizada")).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole("checkbox", { name: "info (1)" }));
    expect(screen.getByText("Unidad normalizada")).toBeInTheDocument();
  });

  it("dice cuántas observaciones quedan ocultas por el filtro", async () => {
    const info = { archivo: "a.xlsx", ubicacion: "Hoja 1", fila: 2, codigo: "01.01",
      nivel: "info" as const, mensaje: "Unidad normalizada" };
    render(<VistaResultado resultado={{ ...resultado, observaciones: [info, info] }} />);
    await userEvent.click(screen.getByRole("tab", { name: "Observaciones (2)" }));
    expect(screen.getByRole("tabpanel")).toHaveTextContent("Mostrando 0 de 2 · 2 ocultas");
    await userEvent.click(screen.getByRole("checkbox", { name: "info (2)" }));
    expect(screen.getByRole("tabpanel")).not.toHaveTextContent("Mostrando");
  });

  it("no ofrece Comparación si no hay con qué comparar", () => {
    render(<VistaResultado resultado={resultado} />);
    expect(screen.queryByRole("tab", { name: "Comparación" })).not.toBeInTheDocument();
  });

  it("muestra la comparación y, si se pide, las partidas sin cambio", async () => {
    render(<VistaResultado resultado={{ ...resultado, comparacion }} />);
    await userEvent.click(screen.getByRole("tab", { name: "Comparación" }));
    const panel = screen.getByRole("tabpanel");
    expect(panel).toHaveTextContent("S/ 1,000.00 → S/ 1,500.00");
    expect(panel).toHaveTextContent("+S/ 500.00 (+50.00 %)");
    expect(panel).toHaveTextContent("respecto a Entrega 1 – planos rev. A");
    expect(filas()).toHaveLength(2);
    expect(filas()[1]).toHaveTextContent("▲aumentó");
    expect(filas()[1]).toHaveTextContent("+400.00");
    await userEvent.click(screen.getByRole("checkbox", { name: "Mostrar partidas sin cambio" }));
    expect(filas()).toHaveLength(3);
  });

  it("cambia de pestaña con las flechas del teclado", async () => {
    render(<VistaResultado resultado={resultado} />);
    screen.getByRole("tab", { name: "Presupuesto" }).focus();
    await userEvent.keyboard("{ArrowRight}");
    expect(screen.getByRole("tab", { name: "Observaciones (2)" })).toHaveFocus();
    expect(screen.getByRole("tab", { name: "Observaciones (2)" })).toHaveAttribute("aria-selected", "true");
  });

  it("descarga el Excel de la versión", async () => {
    const blob = new Blob(["x"]);
    const excel = vi.spyOn(api, "excelVersion").mockResolvedValue({ blob, nombre: "r.xlsx" });
    const descargar = vi.spyOn(api, "descargar").mockImplementation(() => {});
    render(<VistaResultado resultado={resultado} />);
    await userEvent.click(screen.getByRole("button", { name: "Descargar Excel" }));
    expect(excel).toHaveBeenCalledWith(7);
    expect(descargar).toHaveBeenCalledWith(blob, "r.xlsx");
  });

  it("muestra el error de la API si falla la descarga", async () => {
    vi.spyOn(api, "excelVersion").mockRejectedValue(new api.ErrorApi("No existe la versión 7"));
    render(<VistaResultado resultado={resultado} />);
    await userEvent.click(screen.getByRole("button", { name: "Descargar Excel" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("No existe la versión 7");
  });
});
