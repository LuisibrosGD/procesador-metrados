import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import * as api from "../api";
import Historial from "../paginas/Historial";
import { comparacion, resultado, versiones } from "./muestras";

beforeEach(() => {
  vi.spyOn(api, "versiones").mockResolvedValue(versiones);
});

const listo = () => screen.findByRole("cell", { name: "Mi entrega" });
const boton = (nombre: string) => screen.getByRole("button", { name: nombre });

describe("Historial", () => {
  it("lista las versiones", async () => {
    render(<Historial />);
    await listo();
    const filas = within(screen.getByRole("table")).getAllByRole("row");
    expect(filas).toHaveLength(4);
    expect(filas[1]).toHaveTextContent("14/12/2026 10:00");
    expect(filas[1]).toHaveTextContent("S/ 1,500.00");
  });

  it("compara por defecto las dos entregas de ejemplo", async () => {
    const comparar = vi.spyOn(api, "comparar").mockResolvedValue(comparacion);
    render(<Historial />);
    await listo();
    expect(screen.getByLabelText("Versión A (anterior)")).toHaveValue("1");
    expect(screen.getByLabelText("Versión B (nueva)")).toHaveValue("2");
    await userEvent.click(boton("Comparar"));
    expect(comparar).toHaveBeenCalledWith(1, 2);
    expect(await screen.findByText("Concreto en zapatas")).toBeInTheDocument();
  });

  it("compara las versiones elegidas y descarga su Excel", async () => {
    const comparar = vi.spyOn(api, "comparar").mockResolvedValue(comparacion);
    const excel = vi.spyOn(api, "compararExcel").mockResolvedValue({ blob: new Blob(), nombre: "c.xlsx" });
    vi.spyOn(api, "descargar").mockImplementation(() => {});
    render(<Historial />);
    await listo();
    await userEvent.selectOptions(screen.getByLabelText("Versión B (nueva)"), "3");
    await userEvent.click(boton("Comparar"));
    expect(comparar).toHaveBeenCalledWith(1, 3);
    await userEvent.click(boton("Excel de comparación"));
    expect(excel).toHaveBeenCalledWith(1, 3);
  });

  it("quita la comparación mostrada al cambiar la selección", async () => {
    vi.spyOn(api, "comparar").mockResolvedValue(comparacion);
    render(<Historial />);
    await listo();
    await userEvent.click(boton("Comparar"));
    await screen.findByText("Concreto en zapatas");
    await userEvent.selectOptions(screen.getByLabelText("Versión B (nueva)"), "3");
    expect(screen.queryByText("Concreto en zapatas")).not.toBeInTheDocument();
  });

  it("no compara una versión consigo misma", async () => {
    const comparar = vi.spyOn(api, "comparar");
    render(<Historial />);
    await listo();
    await userEvent.selectOptions(screen.getByLabelText("Versión B (nueva)"), "1");
    await userEvent.click(boton("Comparar"));
    expect(screen.getByRole("alert")).toHaveTextContent("Elija dos versiones distintas");
    expect(comparar).not.toHaveBeenCalled();
  });

  it("«Ver» abre una ventana con el resultado de la versión; Esc la cierra", async () => {
    const detalle = vi.spyOn(api, "version").mockResolvedValue(resultado);
    render(<Historial />);
    await listo();
    await userEvent.click(boton("Ver Mi entrega"));
    expect(detalle).toHaveBeenCalledWith(3);
    const ventana = within(screen.getByRole("dialog", { name: "Detalle: Mi entrega" }));
    expect(await ventana.findByRole("heading", { name: "Entrega de prueba" })).toBeInTheDocument();
    await userEvent.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(boton("Ver Mi entrega")).toHaveFocus();
  });

  it("si no puede abrir la versión, muestra el error dentro de la ventana", async () => {
    vi.spyOn(api, "version").mockRejectedValue(new api.ErrorApi("No existe la versión 3"));
    render(<Historial />);
    await listo();
    await userEvent.click(boton("Ver Mi entrega"));
    const ventana = within(screen.getByRole("dialog"));
    expect(await ventana.findByRole("alert")).toHaveTextContent("No existe la versión 3");
  });

  it("los botones de acciones son iconos con nombre y ayuda", async () => {
    render(<Historial />);
    await listo();
    for (const [nombre, ayuda] of [
      ["Ver Mi entrega", "Ver detalle"],
      ["Excel de Mi entrega", "Descargar Excel"],
      ["Borrar Mi entrega", "Borrar"],
    ]) {
      expect(boton(nombre)).toHaveAttribute("title", ayuda);
      expect(boton(nombre).querySelector("svg")).not.toBeNull();
      expect(boton(nombre)).not.toHaveTextContent(/\w/);
    }
  });

  it("descarga el Excel de una versión desde la tabla", async () => {
    const excel = vi.spyOn(api, "excelVersion").mockResolvedValue({ blob: new Blob(), nombre: "r.xlsx" });
    const descargar = vi.spyOn(api, "descargar").mockImplementation(() => {});
    render(<Historial />);
    await listo();
    await userEvent.click(boton("Excel de Mi entrega"));
    expect(excel).toHaveBeenCalledWith(3);
    expect(descargar).toHaveBeenCalledOnce();
  });

  it("muestra el error de la API si no puede listar", async () => {
    vi.spyOn(api, "versiones").mockRejectedValue(new api.ErrorApi("No se pudo conectar con el servidor"));
    render(<Historial />);
    expect(await screen.findByRole("alert")).toHaveTextContent("No se pudo conectar con el servidor");
  });
});

describe("Historial: borrar versiones", () => {
  const confirmacion = () => within(screen.getByRole("dialog", { name: "Borrar versión" }));

  it("pide confirmación en una ventana, borra y vuelve a cargar la lista", async () => {
    const borrar = vi.spyOn(api, "borrarVersion").mockResolvedValue();
    render(<Historial />);
    await listo();
    await userEvent.click(boton("Borrar Mi entrega"));
    expect(confirmacion().getByText("«Mi entrega»")).toBeInTheDocument();
    expect(confirmacion().getByRole("button", { name: "Cancelar" })).toHaveFocus();
    expect(borrar).not.toHaveBeenCalled();
    vi.mocked(api.versiones).mockResolvedValue(versiones.slice(1));
    await userEvent.click(confirmacion().getByRole("button", { name: "Sí, borrar" }));
    expect(borrar).toHaveBeenCalledWith(3);
    expect(await screen.findByRole("status")).toHaveTextContent("Se borró «Mi entrega»");
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(screen.queryByRole("cell", { name: "Mi entrega" })).not.toBeInTheDocument();
  });

  it("Cancelar no borra nada", async () => {
    const borrar = vi.spyOn(api, "borrarVersion").mockResolvedValue();
    render(<Historial />);
    await listo();
    await userEvent.click(boton("Borrar Mi entrega"));
    await userEvent.click(confirmacion().getByRole("button", { name: "Cancelar" }));
    expect(borrar).not.toHaveBeenCalled();
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(boton("Borrar Mi entrega")).toBeInTheDocument();
  });

  it("las versiones de ejemplo no tienen botón de borrar", async () => {
    render(<Historial />);
    await listo();
    expect(screen.queryByRole("button", { name: /^Borrar Entrega/ })).not.toBeInTheDocument();
  });

  it("si la API rechaza el borrado, muestra el error en la ventana y no la cierra", async () => {
    vi.spyOn(api, "borrarVersion").mockRejectedValue(new api.ErrorApi("No existe la versión 3"));
    render(<Historial />);
    await listo();
    await userEvent.click(boton("Borrar Mi entrega"));
    await userEvent.click(confirmacion().getByRole("button", { name: "Sí, borrar" }));
    expect(await confirmacion().findByRole("alert")).toHaveTextContent("No existe la versión 3");
  });
});
