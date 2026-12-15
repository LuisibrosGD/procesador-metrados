import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import * as api from "../api";
import App from "../App";

const abrir = (ruta = "/") =>
  render(
    <MemoryRouter initialEntries={[ruta]}>
      <App />
    </MemoryRouter>,
  );

describe("diseño general", () => {
  it("muestra el menú, el proyecto y el pie, y / lleva a Procesar", async () => {
    vi.spyOn(api, "esperarApi").mockResolvedValue();
    abrir("/");
    expect(screen.getByRole("link", { name: "Procesar" })).toHaveAttribute("href", "/procesar");
    expect(screen.getByRole("link", { name: "Registrar metrado" })).toHaveAttribute("href", "/registrar");
    expect(screen.getByRole("link", { name: "Historial" })).toHaveAttribute("href", "/historial");
    expect(screen.getByText("Procesador de Metrados")).toBeInTheDocument();
    expect(screen.getByText("Edificio Multifamiliar Demo")).toBeInTheDocument();
    expect(screen.getByText("Datos ficticios — proyecto de portafolio")).toBeInTheDocument();
    expect(await screen.findByRole("heading", { name: "Procesar metrados" })).toBeInTheDocument();
  });

  it("navega entre las secciones sin volver a conectar", async () => {
    const esperar = vi.spyOn(api, "esperarApi").mockResolvedValue();
    abrir("/procesar");
    await screen.findByRole("heading", { name: "Procesar metrados" });
    await userEvent.click(screen.getByRole("link", { name: "Historial" }));
    expect(screen.getByRole("heading", { name: "Historial de versiones" })).toBeInTheDocument();
    await userEvent.click(screen.getByRole("link", { name: "Registrar metrado" }));
    expect(screen.getByRole("heading", { name: "Registrar metrado" })).toBeInTheDocument();
    expect(esperar).toHaveBeenCalledOnce();
  });

  it("avisa que está conectando mientras la API despierta", () => {
    vi.spyOn(api, "esperarApi").mockReturnValue(new Promise(() => {}));
    abrir("/procesar");
    expect(screen.getByRole("status")).toHaveTextContent("Conectando con el servidor…");
    expect(screen.queryByRole("heading", { name: "Procesar metrados" })).not.toBeInTheDocument();
  });

  it("si no logra conectar, muestra el error y permite reintentar", async () => {
    vi.spyOn(api, "esperarApi")
      .mockRejectedValueOnce(new api.ErrorApi("No se pudo conectar con el servidor"))
      .mockResolvedValueOnce();
    abrir("/procesar");
    expect(await screen.findByRole("alert")).toHaveTextContent("No se pudo conectar con el servidor");
    await userEvent.click(screen.getByRole("button", { name: "Reintentar" }));
    expect(await screen.findByRole("heading", { name: "Procesar metrados" })).toBeInTheDocument();
  });

  it("cancela la espera al desmontarse", () => {
    const esperar = vi.spyOn(api, "esperarApi").mockReturnValue(new Promise(() => {}));
    const { unmount } = abrir("/procesar");
    const signal = esperar.mock.calls[0][0]?.signal;
    expect(signal?.aborted).toBe(false);
    unmount();
    expect(signal?.aborted).toBe(true);
  });
});
