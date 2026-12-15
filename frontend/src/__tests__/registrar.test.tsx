import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import * as api from "../api";
import { medida } from "../formato";
import Registrar from "../paginas/Registrar";
import type { Borrador, BorradorResumen, FilaRegistro, PartidaCatalogo } from "../tipos";
import { resultado, versiones } from "./muestras";

const partida = (codigo: string, descripcion: string, unidad: string, especialidad: string) =>
  ({ codigo, descripcion, unidad, especialidad, precio_unitario: 1 }) satisfies PartidaCatalogo;

const catalogo: PartidaCatalogo[] = [
  partida("10.01", "Salida de agua fría", "pto", "Instalaciones"),
  partida("05.01", "Muro de ladrillo", "m²", "Arquitectura"),
  partida("01.03", "Concreto en zapatas", "m³", "Estructuras"),
  partida("01.04", "Acero en zapatas", "kg", "Estructuras"),
];

const zapata: FilaRegistro = {
  id: 11, codigo: "01.03", descripcion: "Concreto en zapatas", unidad: "m³", especialidad: "Estructuras",
  elemento: "Zapata Z-1", veces: 4, largo: 1.2, ancho: 1.2, alto: 0.5, cantidad: null, parcial: 2.88,
};
const otraZapata: FilaRegistro = { ...zapata, id: 12, elemento: "Zapata Z-2", veces: 2, parcial: 1.44 };

const resumen = (id: number, nombre: string, n_filas: number, es_ejemplo: boolean): BorradorResumen =>
  ({ id, nombre, n_filas, es_ejemplo, modificado: "2026-12-14T10:00:00-05:00" });
const detalle = (id: number, nombre: string, es_ejemplo: boolean, filas: FilaRegistro[]): Borrador =>
  ({ id, nombre, es_ejemplo, filas, modificado: "2026-12-14T10:00:00-05:00" });

const visitante = resumen(2, "Mi torre", 2, false);
const ejemplo = resumen(1, "Ejemplo de registro", 2, true);
const borradores: Record<number, Borrador> = {
  1: detalle(1, "Ejemplo de registro", true, [zapata, otraZapata]),
  2: detalle(2, "Mi torre", false, [zapata, otraZapata]),
};

beforeEach(() => {
  vi.spyOn(api, "catalogo").mockResolvedValue(catalogo);
  vi.spyOn(api, "versiones").mockResolvedValue(versiones);
  vi.spyOn(api, "borradores").mockResolvedValue([visitante, ejemplo]);
  vi.spyOn(api, "borrador").mockImplementation((id) => Promise.resolve(borradores[id]));
});

const boton = (nombre: string | RegExp) => screen.getByRole("button", { name: nombre });
const sinBoton = (nombre: string | RegExp) =>
  expect(screen.queryByRole("button", { name: nombre })).not.toBeInTheDocument();
const abrir = async (nombre = "Mi torre") => {
  render(<Registrar />);
  await screen.findByRole("heading", { name: nombre, level: 2 });
};
const elegirEjemplo = async () => {
  await abrir();
  await userEvent.click(boton(/^Ejemplo de registro/));
  await screen.findByRole("heading", { name: "Ejemplo de registro", level: 2 });
};
const nueva = () => within(screen.getByRole("form", { name: "Agregar una fila" }));
const elegirPartida = (codigo: string) =>
  userEvent.selectOptions(nueva().getByLabelText("Partida"), codigo);
const escribir = async (etiqueta: string, texto: string) => {
  const campo = nueva().getByLabelText(etiqueta);
  await userEvent.clear(campo);
  await userEvent.type(campo, texto);
};
const tablaFilas = () => within(screen.getByRole("table", { name: "Filas del borrador" }));

describe("Registrar: borradores", () => {
  it("lista los borradores con sus filas y marca el ejemplo", async () => {
    await abrir();
    expect(boton(/^Mi torre/)).toHaveTextContent("2 filas");
    expect(boton(/^Mi torre/)).toHaveAttribute("aria-current", "true");
    expect(boton(/^Ejemplo de registro/)).toHaveTextContent("Ejemplo");
  });

  it("crea un borrador y lo deja seleccionado", async () => {
    const crear = vi.spyOn(api, "crearBorrador").mockResolvedValue({ id: 3, nombre: "Torre B" });
    borradores[3] = detalle(3, "Torre B", false, []);
    await abrir();
    vi.mocked(api.borradores).mockResolvedValue([resumen(3, "Torre B", 0, false), visitante, ejemplo]);
    await userEvent.click(boton("Nuevo borrador"));
    await userEvent.type(screen.getByLabelText("Nombre del borrador"), "Torre B");
    await userEvent.click(boton("Crear"));
    expect(crear).toHaveBeenCalledWith("Torre B");
    expect(await screen.findByRole("heading", { name: "Torre B", level: 2 })).toBeInTheDocument();
    expect(screen.getByText("Este borrador todavía no tiene filas.")).toBeInTheDocument();
    expect(screen.queryByLabelText("Nombre del borrador")).not.toBeInTheDocument();
  });

  it("muestra el error de la API al crear", async () => {
    vi.spyOn(api, "crearBorrador").mockRejectedValue(new api.ErrorApi("El nombre del borrador es obligatorio"));
    await abrir();
    await userEvent.click(boton("Nuevo borrador"));
    await userEvent.click(boton("Crear"));
    expect(screen.getByRole("alert")).toHaveTextContent("El nombre del borrador es obligatorio");
  });

  it("borra un borrador de visitante solo tras confirmar", async () => {
    const borrar = vi.spyOn(api, "borrarBorrador").mockResolvedValue();
    await abrir();
    await userEvent.click(boton("Borrar borrador"));
    await userEvent.click(boton("Cancelar"));
    expect(borrar).not.toHaveBeenCalled();
    await userEvent.click(boton("Borrar borrador"));
    vi.mocked(api.borradores).mockResolvedValue([ejemplo]);
    await userEvent.click(boton("Sí, borrar"));
    expect(borrar).toHaveBeenCalledWith(2);
    expect(await screen.findByRole("heading", { name: "Ejemplo de registro", level: 2 })).toBeInTheDocument();
  });

  it("el error de carga no desaparece", async () => {
    vi.mocked(api.borradores).mockRejectedValue(new api.ErrorApi("No se pudo conectar con el servidor"));
    render(<Registrar />);
    await new Promise((listo) => setTimeout(listo, 50));
    expect(screen.getByRole("alert")).toHaveTextContent("No se pudo conectar con el servidor");
  });

  it("el error del catálogo no desaparece al elegir el primer borrador", async () => {
    vi.mocked(api.catalogo).mockRejectedValue(new api.ErrorApi("El servidor respondió con un error (502)"));
    await abrir();
    await new Promise((listo) => setTimeout(listo, 50));
    expect(screen.getByRole("alert")).toHaveTextContent("El servidor respondió con un error (502)");
  });

  it("muestra el error de la API si no puede cargar", async () => {
    vi.mocked(api.borradores).mockRejectedValue(new api.ErrorApi("No se pudo conectar con el servidor"));
    render(<Registrar />);
    expect(await screen.findByRole("alert")).toHaveTextContent("No se pudo conectar con el servidor");
  });
});

describe("Registrar: borrador de ejemplo", () => {
  it("muestra el aviso y ningún control de edición", async () => {
    await elegirEjemplo();
    expect(screen.getByText(/Este borrador es un ejemplo y no se puede modificar/)).toHaveTextContent(
      "Este borrador es un ejemplo y no se puede modificar. Cree un borrador nuevo para registrar " +
        "filas. Sí puede procesarlo y descargarlo.",
    );
    expect(tablaFilas().getByText("Zapata Z-1")).toBeInTheDocument();
    sinBoton("Agregar");
    sinBoton(/^Editar/);
    sinBoton(/^Borrar/);
    expect(screen.queryByRole("form", { name: "Agregar una fila" })).not.toBeInTheDocument();
    expect(boton("Descargar Excel")).toBeEnabled();
    expect(boton("Procesar este metrado")).toBeEnabled();
  });
});

describe("Registrar: tabla y subtotales", () => {
  it("muestra las columnas, deja vacías las celdas sin dato y suma por partida", async () => {
    await abrir();
    const celdas = within(tablaFilas().getAllByRole("row")[1]).getAllByRole("cell");
    expect(celdas.slice(0, 11).map((c) => c.textContent)).toEqual([
      "Estructuras", "01.03", "Concreto en zapatas", "Zapata Z-1",
      "4.00", "1.20", "1.20", "0.50", "", "2.88", "m³",
    ]);
    const subtotales = within(screen.getByRole("table", { name: "Subtotal por partida" }));
    expect(subtotales.getAllByRole("row")).toHaveLength(2);
    expect(subtotales.getAllByRole("row")[1]).toHaveTextContent("01.03Concreto en zapatas4.32m³");
  });

  it("muestra las medidas de tres decimales sin redondearlas", () => {
    expect(medida(0.125)).toBe("0.125");
    expect(medida(0.3)).toBe("0.30");
    expect(medida(1250)).toBe("1,250.00");
    expect(medida(null)).toBe("");
  });
});

describe("Registrar: fila nueva", () => {
  it("agrupa las partidas por especialidad y filtra por código o descripción", async () => {
    await abrir();
    const lista = nueva().getByLabelText("Partida");
    const grupos = () => [...lista.querySelectorAll("optgroup")].map((g) => g.label);
    expect(grupos()).toEqual(["Estructuras", "Arquitectura", "Instalaciones"]);
    await userEvent.type(nueva().getByLabelText("Buscar partida"), "fria");
    expect(grupos()).toEqual(["Instalaciones"]);
    await userEvent.clear(nueva().getByLabelText("Buscar partida"));
    await userEvent.type(nueva().getByLabelText("Buscar partida"), "05.0");
    expect(within(lista).getAllByRole("option")).toHaveLength(1);
  });

  it("no deja marcada ninguna partida antes de elegirla, para poder hacer clic en la primera", async () => {
    await abrir();
    const lista = nueva().getByLabelText<HTMLSelectElement>("Partida");
    expect(lista.selectedIndex).toBe(-1);
    await userEvent.type(nueva().getByLabelText("Buscar partida"), "zapatas");
    expect(lista.selectedIndex).toBe(-1);
  });

  it("pide largo, ancho y alto en m³ y muestra el parcial mientras se escribe", async () => {
    const agregar = vi.spyOn(api, "agregarFila").mockResolvedValue(zapata);
    await abrir();
    await elegirPartida("01.03");
    for (const m of ["Largo", "Ancho", "Alto"]) expect(nueva().getByLabelText(m)).toBeInTheDocument();
    expect(nueva().queryByLabelText("Cantidad")).not.toBeInTheDocument();
    expect(nueva().getByLabelText("Veces")).toHaveValue(1);
    await escribir("Elemento", "Columna C-1");
    await escribir("Veces", "12");
    await escribir("Largo", "0.3");
    await escribir("Ancho", "0.5");
    await escribir("Alto", "2.8");
    expect(nueva().getByTestId("parcial-previo")).toHaveTextContent("5.04 m³");
    await userEvent.click(nueva().getByRole("button", { name: "Agregar" }));
    expect(agregar).toHaveBeenCalledWith(2, {
      codigo: "01.03", elemento: "Columna C-1", veces: 12, largo: 0.3, ancho: 0.5, alto: 2.8,
    });
    await waitFor(() => expect(nueva().getByLabelText("Elemento")).toHaveValue(""));
    expect(nueva().getByLabelText("Largo")).toHaveValue(null);
    expect(nueva().getByLabelText("Veces")).toHaveValue(1);
    expect(vi.mocked(api.borrador).mock.calls.length).toBe(2);
  });

  it("pide solo cantidad en una partida en kg", async () => {
    await abrir();
    await elegirPartida("01.04");
    expect(nueva().getByLabelText("Cantidad")).toBeInTheDocument();
    expect(nueva().queryByLabelText("Largo")).not.toBeInTheDocument();
  });

  it("si la API rechaza la fila, muestra el mensaje y conserva lo escrito", async () => {
    vi.spyOn(api, "agregarFila").mockRejectedValue(
      new api.ErrorApi("Para m³ se necesitan largo, ancho y alto"),
    );
    await abrir();
    await elegirPartida("01.03");
    await escribir("Elemento", "Columna C-1");
    await userEvent.click(nueva().getByRole("button", { name: "Agregar" }));
    expect(nueva().getByRole("alert")).toHaveTextContent("Para m³ se necesitan largo, ancho y alto");
    expect(nueva().getByLabelText("Elemento")).toHaveValue("Columna C-1");
  });

  it("muestra la regla de medidas", async () => {
    await abrir();
    expect(screen.getByText(/m → largo; m² → largo × ancho/)).toBeInTheDocument();
  });
});

describe("Registrar: editar y borrar filas", () => {
  it("edita en la misma fila solo las medidas de su unidad", async () => {
    const editar = vi.spyOn(api, "editarFila").mockResolvedValue(zapata);
    await abrir();
    await userEvent.click(boton("Editar Zapata Z-1"));
    expect(tablaFilas().queryByLabelText("Cantidad")).not.toBeInTheDocument();
    const veces = tablaFilas().getByLabelText("Veces");
    await userEvent.clear(veces);
    await userEvent.type(veces, "6");
    await userEvent.click(boton("Guardar"));
    expect(editar).toHaveBeenCalledWith(2, 11, {
      codigo: "01.03", elemento: "Zapata Z-1", veces: 6, largo: 1.2, ancho: 1.2, alto: 0.5,
    });
    await waitFor(() => sinBoton("Guardar"));
  });

  it("da a los campos en edición ancho para leer el valor completo", async () => {
    const largo = "Zanja eje A-B tramo 1 junto a la cisterna";
    borradores[5] = detalle(5, "Nombres largos", false, [{ ...zapata, elemento: largo, largo: 1250.125 }]);
    vi.mocked(api.borradores).mockResolvedValue([resumen(5, "Nombres largos", 1, false)]);
    await abrir("Nombres largos");
    await userEvent.click(boton(`Editar ${largo}`));
    const elemento = tablaFilas().getByLabelText<HTMLInputElement>("Elemento");
    expect(elemento).toHaveClass("edicion-texto");
    expect(elemento.size).toBeGreaterThanOrEqual(largo.length);
    expect(tablaFilas().getByLabelText("Largo")).toHaveClass("edicion-numero");
  });

  it("cancelar no guarda", async () => {
    const editar = vi.spyOn(api, "editarFila");
    await abrir();
    await userEvent.click(boton("Editar Zapata Z-1"));
    await userEvent.type(tablaFilas().getByLabelText("Elemento"), " cambiado");
    await userEvent.click(boton("Cancelar"));
    expect(editar).not.toHaveBeenCalled();
    expect(tablaFilas().getByText("Zapata Z-1")).toBeInTheDocument();
  });

  it("si la API rechaza el cambio, sigue en edición con el mensaje", async () => {
    vi.spyOn(api, "editarFila").mockRejectedValue(new api.ErrorApi("El elemento es obligatorio"));
    await abrir();
    await userEvent.click(boton("Editar Zapata Z-1"));
    await userEvent.clear(tablaFilas().getByLabelText("Elemento"));
    await userEvent.click(boton("Guardar"));
    expect(screen.getByRole("alert")).toHaveTextContent("El elemento es obligatorio");
    expect(tablaFilas().getByLabelText("Elemento")).toHaveValue("");
  });

  it("borra una fila", async () => {
    const borrar = vi.spyOn(api, "borrarFila").mockResolvedValue();
    await abrir();
    await userEvent.click(boton("Borrar Zapata Z-2"));
    expect(borrar).toHaveBeenCalledWith(2, 12);
    expect(vi.mocked(api.borrador).mock.calls.length).toBe(2);
  });
});

describe("Registrar: descargar y procesar", () => {
  it("descarga el Excel del borrador", async () => {
    const excel = vi.spyOn(api, "excelBorrador").mockResolvedValue({ blob: new Blob(), nombre: "r.xlsx" });
    vi.spyOn(api, "descargar").mockImplementation(() => {});
    await abrir();
    await userEvent.click(boton("Descargar Excel"));
    expect(excel).toHaveBeenCalledWith(2);
  });

  it("exige el nombre de la versión", async () => {
    const procesar = vi.spyOn(api, "procesarBorrador");
    await abrir();
    await userEvent.click(boton("Procesar este metrado"));
    expect(screen.getByRole("alert")).toHaveTextContent("El nombre de la versión es obligatorio");
    expect(procesar).not.toHaveBeenCalled();
  });

  it("procesa con archivos opcionales y muestra el resultado", async () => {
    const procesar = vi.spyOn(api, "procesarBorrador").mockResolvedValue(resultado);
    await abrir();
    await userEvent.type(screen.getByLabelText("Nombre de la versión"), "Entrega 3");
    await userEvent.selectOptions(screen.getByLabelText("Comparar con"), "1");
    await userEvent.upload(screen.getByLabelText(/Arrastre aquí/), new File(["x"], "extra.pdf"));
    await userEvent.click(boton("Procesar este metrado"));
    expect(procesar).toHaveBeenCalledWith(2, {
      nombre: "Entrega 3", compararCon: 1,
      archivos: [expect.objectContaining({ name: "extra.pdf" })],
    });
    expect(await screen.findByRole("heading", { name: "Entrega de prueba" })).toBeInTheDocument();
  });
});
