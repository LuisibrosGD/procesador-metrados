import { describe, expect, it } from "vitest";
import css from "../estilos/base.css?raw";

const variable = (nombre: string) => {
  const valor = new RegExp(`--${nombre}:\\s*(#[0-9a-f]{6})`, "i").exec(css)?.[1];
  if (!valor) throw new Error(`Falta la variable --${nombre}`);
  return valor;
};

function luminancia(hex: string): number {
  const [r, g, b] = [1, 3, 5].map((i) => {
    const c = parseInt(hex.slice(i, i + 2), 16) / 255;
    return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function contraste(a: string, b: string): number {
  const [claro, oscuro] = [luminancia(a), luminancia(b)].sort((x, y) => y - x);
  return (claro + 0.05) / (oscuro + 0.05);
}

describe("anillo de foco", () => {
  it.each([
    ["foco", "blanco"],
    ["foco", "papel"],
    ["foco", "petroleo-100"],
    ["foco-lateral", "petroleo-900"],
    ["foco-lateral", "petroleo-700"],
  ])("--%s contrasta al menos 3:1 sobre --%s", (anillo, fondo) => {
    expect(contraste(variable(anillo), variable(fondo))).toBeGreaterThanOrEqual(3);
  });

  it("todos los contornos usan las variables de foco", () => {
    const contornos = [...css.matchAll(/outline(?:-color)?:\s*([^;]+);/g)].map((m) => m[1]);
    expect(contornos.length).toBeGreaterThan(0);
    for (const c of contornos) expect(c).toMatch(/var\(--foco(-lateral)?\)/);
  });
});

describe("edición en la tabla", () => {
  it("los números caben enteros (1250.125 y las flechas del campo)", () => {
    expect(css).toMatch(/\.tabla input\.edicion-numero\s*{[^}]*min-width:\s*12ch/);
    expect(css).toMatch(/\.tabla input\.edicion-texto\s*{[^}]*width:\s*auto/);
  });
});
