import { describe, expect, it, vi } from "vitest";
import * as api from "../api";

function simularFetch(...respuestas: (Response | Error)[]) {
  const fn = vi.fn<typeof fetch>();
  for (const r of respuestas) {
    if (r instanceof Error) fn.mockRejectedValueOnce(r);
    else fn.mockResolvedValueOnce(r);
  }
  vi.stubGlobal("fetch", fn);
  return fn;
}

const json = (cuerpo: unknown, status = 200) =>
  new Response(JSON.stringify(cuerpo), { status, headers: { "Content-Type": "application/json" } });

describe("errores", () => {
  it("muestra el detalle de la API tal cual", async () => {
    simularFetch(json({ detalle: "Para m³ se necesitan largo, ancho y alto" }, 400));
    const error = await api.agregarFila(3, { codigo: "02.01", elemento: "Z-1", veces: 1 })
      .catch((e: unknown) => e);
    expect(error).toBeInstanceOf(api.ErrorApi);
    expect(error).toHaveProperty("message", "Para m³ se necesitan largo, ancho y alto");
  });

  it("explica en español una respuesta de error que no es JSON", async () => {
    simularFetch(new Response("<html>Bad gateway</html>", { status: 502 }));
    await expect(api.versiones()).rejects.toThrow("El servidor respondió con un error (502)");
  });

  it("explica un fallo de red", async () => {
    simularFetch(new TypeError("Failed to fetch"));
    await expect(api.versiones()).rejects.toThrow("No se pudo conectar con el servidor");
  });

  it("no lanza un error de parseo si un 200 no trae JSON", async () => {
    simularFetch(new Response("<html></html>"));
    await expect(api.versiones()).rejects.toThrow("Respuesta inesperada del servidor");
  });
});

describe("peticiones", () => {
  const archivo = new File(["x"], "metrado.xlsx");

  it("envía el formulario de procesar con los nombres que espera la API", async () => {
    const fn = simularFetch(json({ id: 1 }));
    await api.procesar({ archivos: [archivo, archivo], precios: archivo, nombre: "Rev. C", compararCon: 2 });
    const [url, opciones] = fn.mock.calls[0];
    expect(url).toBe("http://localhost:8000/procesar");
    expect(opciones?.method).toBe("POST");
    const cuerpo = opciones?.body as FormData;
    expect(cuerpo.getAll("archivos")).toHaveLength(2);
    expect(cuerpo.get("precios")).toBeInstanceOf(File);
    expect(cuerpo.get("nombre")).toBe("Rev. C");
    expect(cuerpo.get("comparar_con")).toBe("2");
  });

  it("omite lo opcional al procesar un borrador", async () => {
    const fn = simularFetch(json({ id: 1 }));
    await api.procesarBorrador(4, { nombre: "Rev. C" });
    const [url, opciones] = fn.mock.calls[0];
    expect(url).toBe("http://localhost:8000/borradores/4/procesar");
    const cuerpo = opciones?.body as FormData;
    expect([...cuerpo.keys()]).toEqual(["nombre"]);
  });

  it("edita una fila con JSON", async () => {
    const fn = simularFetch(json({ id: 9 }));
    await api.editarFila(4, 9, { codigo: "02.01", elemento: "Z-1", veces: 2, largo: 1 });
    const [url, opciones] = fn.mock.calls[0];
    expect(url).toBe("http://localhost:8000/borradores/4/filas/9");
    expect(opciones?.method).toBe("PUT");
    expect(opciones?.headers).toEqual({ "Content-Type": "application/json" });
    expect(JSON.parse(opciones?.body as string)).toMatchObject({ veces: 2, largo: 1 });
  });

  it("acepta una respuesta 204 sin cuerpo al borrar", async () => {
    simularFetch(new Response(null, { status: 204 }), new Response(null, { status: 204 }));
    await expect(api.borrarFila(4, 9)).resolves.toBeUndefined();
    await expect(api.borrarBorrador(4)).resolves.toBeUndefined();
  });
});

describe("descargas", () => {
  it("toma el nombre de Content-Disposition", async () => {
    simularFetch(new Response("xlsx", {
      headers: { "Content-Disposition": 'attachment; filename="resumen_rev-b.xlsx"' },
    }));
    const excel = await api.excelVersion(2);
    expect(excel.nombre).toBe("resumen_rev-b.xlsx");
    expect(excel.blob.size).toBe(4);
  });

  it("usa un nombre de respaldo si falta la cabecera", async () => {
    simularFetch(new Response("xlsx"));
    expect((await api.excelVersion(2)).nombre).toBe("metrado.xlsx");
  });

  it("pide el Excel de la comparación", async () => {
    const fn = simularFetch(new Response("xlsx"));
    await api.compararExcel(1, 2);
    expect(fn.mock.calls[0][0]).toBe("http://localhost:8000/comparar?anterior=1&nueva=2&formato=xlsx");
  });

  it("descarga con un enlace temporal", () => {
    const crear = vi.fn(() => "blob:x");
    const liberar = vi.fn();
    vi.stubGlobal("URL", Object.assign(class extends URL {}, {
      createObjectURL: crear, revokeObjectURL: liberar,
    }));
    const clic = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(function (
      this: HTMLAnchorElement,
    ) {
      expect(this.download).toBe("metrado.xlsx");
      expect(this.getAttribute("href")).toBe("blob:x");
    });
    api.descargar(new Blob(["x"]), "metrado.xlsx");
    expect(clic).toHaveBeenCalledOnce();
    expect(document.querySelector("a")).toBeNull();
  });
});

describe("esperarApi", () => {
  const caido = () => new TypeError("sin conexión");

  it("resuelve cuando el tercer intento responde", async () => {
    const fn = simularFetch(caido(), new Response("", { status: 503 }), json({ estado: "ok" }));
    await expect(api.esperarApi({ intentos: 3, pausaMs: 0 })).resolves.toBeUndefined();
    expect(fn).toHaveBeenCalledTimes(3);
  });

  it("rechaza si fallan todos los intentos", async () => {
    const fn = simularFetch(caido(), caido(), caido());
    await expect(api.esperarApi({ intentos: 3, pausaMs: 0 })).rejects.toThrow(
      "No se pudo conectar con el servidor",
    );
    expect(fn).toHaveBeenCalledTimes(3);
  });
});

describe("esperarApi: límite de tiempo y cancelación", () => {
  // Una petición colgada: solo termina cuando la abortan.
  const colgado = () => {
    const fn = vi.fn<typeof fetch>(
      (_url, opciones) =>
        new Promise((_ok, mal) => {
          opciones?.signal?.addEventListener("abort", () => mal(new DOMException("", "AbortError")));
        }),
    );
    vi.stubGlobal("fetch", fn);
    return fn;
  };

  it("se rinde a los 120 s aunque las peticiones queden colgadas", async () => {
    vi.useFakeTimers();
    const fn = colgado();
    let fallo: unknown;
    api.esperarApi().catch((e: unknown) => (fallo = e));
    await vi.advanceTimersByTimeAsync(119_000);
    expect(fallo).toBeUndefined();
    await vi.advanceTimersByTimeAsync(1_000);
    expect(fallo).toBeInstanceOf(api.ErrorApi);
    expect(fn.mock.calls.length).toBeLessThanOrEqual(4);
    vi.useRealTimers();
  });

  it("al cancelarla aborta la petición en curso y no reintenta", async () => {
    const fn = colgado();
    const control = new AbortController();
    const promesa = api.esperarApi({ pausaMs: 0, signal: control.signal });
    control.abort();
    await expect(promesa).rejects.toHaveProperty("name", "AbortError");
    expect(fn.mock.calls[0][1]?.signal?.aborted).toBe(true);
    expect(fn).toHaveBeenCalledOnce();
  });

  it("al cancelarla durante la pausa deja de reintentar", async () => {
    const fn = simularFetch(new TypeError("sin conexión"));
    const control = new AbortController();
    const promesa = api.esperarApi({ pausaMs: 60_000, signal: control.signal });
    await vi.waitFor(() => expect(fn).toHaveBeenCalledOnce());
    control.abort();
    await expect(promesa).rejects.toHaveProperty("name", "AbortError");
    expect(fn).toHaveBeenCalledOnce();
  });
});
