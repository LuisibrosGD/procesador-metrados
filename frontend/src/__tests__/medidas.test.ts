import { describe, expect, it } from "vitest";
import { medidasDe, parcialPrevio } from "../medidas";

describe("medidasDe", () => {
  it.each(["m³", "M3", "mt3", "Mts3", "m. 3"])("volumen escrito como %s", (u) => {
    expect(medidasDe(u)).toEqual(["largo", "ancho", "alto"]);
  });

  it.each(["m²", "M2", "mt2", "mts2"])("área escrita como %s", (u) => {
    expect(medidasDe(u)).toEqual(["largo", "ancho"]);
  });

  it.each(["m", "m.", "ML", "mt", "mts"])("longitud escrita como %s", (u) => {
    expect(medidasDe(u)).toEqual(["largo"]);
  });

  it.each(["kg", "und", "glb", "", null])("otra unidad (%s) pide cantidad", (u) => {
    expect(medidasDe(u)).toEqual(["cantidad"]);
  });
});

describe("parcialPrevio", () => {
  const fila = { veces: 12, largo: 0.3, ancho: 0.5, alto: 2.8 };

  it("multiplica veces por las medidas de la unidad", () => {
    expect(parcialPrevio("m³", fila)).toBeCloseTo(5.04);
    expect(parcialPrevio("m", fila)).toBeCloseTo(3.6);
    expect(parcialPrevio("kg", { veces: 2, cantidad: 7 })).toBe(14);
  });

  it("no calcula si falta una medida o no es positiva", () => {
    expect(parcialPrevio("m³", { ...fila, alto: null })).toBeNull();
    expect(parcialPrevio("m³", { ...fila, alto: 0 })).toBeNull();
    expect(parcialPrevio("m³", { ...fila, veces: -1 })).toBeNull();
    expect(parcialPrevio("m³", { ...fila, ancho: NaN })).toBeNull();
  });
});
