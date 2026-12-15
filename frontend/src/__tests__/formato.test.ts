import { describe, expect, it } from "vitest";
import { fecha, numero, signo, soles, solesCorto } from "../formato";

describe("formato", () => {
  it("usa coma de miles y punto decimal", () => {
    expect(numero(1250.5)).toBe("1,250.50");
    expect(numero(-3)).toBe("-3.00");
    expect(numero(2.8, 3)).toBe("2.800");
  });

  it("deja vacío lo que no tiene valor", () => {
    expect(numero(null)).toBe("");
    expect(numero(undefined)).toBe("");
    expect(soles(null)).toBe("");
  });

  it("no muestra un cero negativo", () => {
    expect(numero(-0.001)).toBe("0.00");
  });

  it("escribe soles", () => {
    expect(soles(831808.75)).toBe("S/ 831,808.75");
    expect(soles(-500)).toBe("-S/ 500.00");
  });

  it("antepone + solo a los valores positivos", () => {
    expect(signo(12)).toBe("+12.00");
    expect(signo(-12)).toBe("-12.00");
    expect(signo(0)).toBe("0.00");
    expect(signo(0.001)).toBe("0.00");
    expect(signo(500, soles)).toBe("+S/ 500.00");
    expect(signo(null)).toBe("");
  });

  it("muestra la fecha con la hora de Lima que envía la API", () => {
    expect(fecha("2026-12-14T18:40:12.5-05:00")).toBe("14/12/2026 18:40");
  });
});

describe("solesCorto (etiquetas del gráfico comparado)", () => {
  it.each([
    [385802.2, "S/ 386 mil"],
    [99865.5, "S/ 99.9 mil"],
    [1250000, "S/ 1.3 M"],
    [850, "S/ 850"],
    [0, "S/ 0"],
  ])("%s → %s", (v, texto) => {
    expect(solesCorto(v)).toBe(texto);
  });
});
