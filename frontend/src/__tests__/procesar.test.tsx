import { fireEvent, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import * as api from "../api";
import Procesar from "../paginas/Procesar";
import { resultado, versiones } from "./muestras";

beforeEach(() => {
  vi.spyOn(api, "versiones").mockResolvedValue(versiones);
});

const archivo = (nombre: string, bytes = 3) => new File([new Uint8Array(bytes)], nombre);
const zona = () => screen.getByLabelText(/Arrastre aquí/);
const procesar = () => userEvent.click(screen.getByRole("button", { name: "Procesar" }));
const escribirNombre = (texto: string) =>
  userEvent.type(screen.getByLabelText("Nombre de la versión"), texto);

describe("Procesar", () => {
  it("procesa el ejemplo y muestra el costo", async () => {
    const ejemplo = vi.spyOn(api, "procesarEjemplo").mockResolvedValue(resultado);
    render(<Procesar />);
    await userEvent.click(screen.getByRole("button", { name: "Probar con archivos de ejemplo" }));
    expect(ejemplo).toHaveBeenCalledOnce();
    expect(await screen.findByRole("group", { name: "Costo directo" })).toHaveTextContent("S/ 1,500.00");
  });

  it("indica que está procesando y bloquea los botones", async () => {
    vi.spyOn(api, "procesarEjemplo").mockReturnValue(new Promise(() => {}));
    render(<Procesar />);
    await userEvent.click(screen.getByRole("button", { name: "Probar con archivos de ejemplo" }));
    expect(screen.getByRole("status")).toHaveTextContent("Procesando los archivos…");
    expect(screen.getByRole("button", { name: "Procesar" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Probar con archivos de ejemplo" })).toBeDisabled();
  });

  it("exige el nombre antes de llamar a la API", async () => {
    const enviar = vi.spyOn(api, "procesar");
    render(<Procesar />);
    await procesar();
    expect(screen.getByRole("alert")).toHaveTextContent("El nombre de la versión es obligatorio");
    expect(enviar).not.toHaveBeenCalled();
  });

  it("exige al menos un archivo", async () => {
    const enviar = vi.spyOn(api, "procesar");
    render(<Procesar />);
    await escribirNombre("Rev. C");
    await procesar();
    expect(screen.getByRole("alert")).toHaveTextContent("Suba al menos un archivo de metrados");
    expect(enviar).not.toHaveBeenCalled();
  });

  it("envía los archivos, el nombre y la versión a comparar", async () => {
    const enviar = vi.spyOn(api, "procesar").mockResolvedValue(resultado);
    render(<Procesar />);
    await userEvent.upload(zona(), [archivo("a.xlsx"), archivo("b.pdf")]);
    await escribirNombre("  Rev. C ");
    await screen.findByRole("option", { name: /Mi entrega/ });
    await userEvent.selectOptions(screen.getByLabelText("Comparar con"), "3");
    await procesar();
    expect(enviar).toHaveBeenCalledWith({
      archivos: [expect.objectContaining({ name: "a.xlsx" }), expect.objectContaining({ name: "b.pdf" })],
      nombre: "Rev. C", precios: undefined, compararCon: 3,
    });
    expect(await screen.findByRole("heading", { name: "Entrega de prueba" })).toBeInTheDocument();
  });

  it("permite subir una lista de precios propia y la exige si se elige", async () => {
    const enviar = vi.spyOn(api, "procesar").mockResolvedValue(resultado);
    render(<Procesar />);
    await userEvent.upload(zona(), archivo("a.xlsx"));
    await escribirNombre("Rev. C");
    await userEvent.click(screen.getByRole("radio", { name: "Subir mi Excel" }));
    await procesar();
    expect(screen.getByRole("alert")).toHaveTextContent("Suba su lista de precios");
    await userEvent.upload(screen.getByLabelText("Archivo de precios (.xlsx)"), archivo("precios.xlsx"));
    await procesar();
    expect(enviar.mock.calls[0][0].precios?.name).toBe("precios.xlsx");
  });

  it("muestra tal cual el error de la API", async () => {
    vi.spyOn(api, "procesar").mockRejectedValue(
      new api.ErrorApi("El archivo a.xlsx no contiene una tabla de metrados"),
    );
    render(<Procesar />);
    await userEvent.upload(zona(), archivo("a.xlsx"));
    await escribirNombre("Rev. C");
    await procesar();
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "El archivo a.xlsx no contiene una tabla de metrados",
    );
  });

  it("avisa antes de enviar de los archivos que la API rechazaría", async () => {
    render(<Procesar />);
    const grande = archivo("pesado.pdf", 5 * 1024 * 1024 + 1);
    fireEvent.drop(screen.getByTestId("zona-archivos"), {
      dataTransfer: { files: [grande, archivo("notas.txt"), archivo("bien.xlsx")] },
    });
    const avisos = screen.getByRole("alert");
    expect(avisos).toHaveTextContent("pesado.pdf supera 5 MB");
    expect(avisos).toHaveTextContent("notas.txt no es válido: solo se permiten .xlsx y .pdf");
    const lista = screen.getByRole("list", { name: "Archivos elegidos" });
    expect(within(lista).getAllByRole("listitem")).toHaveLength(1);
    await userEvent.click(screen.getByRole("button", { name: "Quitar bien.xlsx" }));
    expect(screen.queryByRole("list", { name: "Archivos elegidos" })).not.toBeInTheDocument();
  });

  it("borra los avisos al quitar un archivo", async () => {
    render(<Procesar />);
    await userEvent.upload(zona(), Array.from({ length: 11 }, (_, i) => archivo(`m${i}.xlsx`)));
    await userEvent.click(screen.getByRole("button", { name: "Quitar m0.xlsx" }));
    expect(screen.queryByText("Se permiten como máximo 10 archivos")).not.toBeInTheDocument();
  });

  it.each([
    ["precios.xls", 3, "La lista de precios precios.xls no es válida: solo .xlsx"],
    ["precios.xlsx", 5 * 1024 * 1024 + 1, "El archivo precios.xlsx supera 5 MB"],
  ])("no envía una lista de precios que la API rechazaría (%s, %i bytes)", async (nombre, bytes, aviso) => {
    const usuario = userEvent.setup({ applyAccept: false });
    const enviar = vi.spyOn(api, "procesar");
    render(<Procesar />);
    await usuario.upload(zona(), archivo("a.xlsx"));
    await usuario.type(screen.getByLabelText("Nombre de la versión"), "Rev. C");
    await usuario.click(screen.getByRole("radio", { name: "Subir mi Excel" }));
    await usuario.upload(screen.getByLabelText("Archivo de precios (.xlsx)"), archivo(nombre, bytes));
    expect(screen.getByRole("alert")).toHaveTextContent(aviso); // avisa al elegirlo
    await usuario.click(screen.getByRole("button", { name: "Procesar" }));
    expect(screen.getAllByRole("alert").at(-1)).toHaveTextContent(aviso);
    expect(enviar).not.toHaveBeenCalled();
  });

  it("no admite más de 10 archivos", async () => {
    render(<Procesar />);
    await userEvent.upload(zona(), Array.from({ length: 11 }, (_, i) => archivo(`m${i}.xlsx`)));
    expect(screen.getByRole("alert")).toHaveTextContent("Se permiten como máximo 10 archivos");
    const lista = screen.getByRole("list", { name: "Archivos elegidos" });
    expect(within(lista).getAllByRole("listitem")).toHaveLength(10);
  });
});
