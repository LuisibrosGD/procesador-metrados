import { describe, expect, it } from "vitest";
import { comprobarUrlApi } from "../entorno";

describe("VITE_API_URL al construir", () => {
  it("detiene la publicación en Render si falta", () => {
    expect(() => comprobarUrlApi({ RENDER: "true" })).toThrow("Falta VITE_API_URL");
    expect(() => comprobarUrlApi({ RENDER: "true", VITE_API_URL: "  " })).toThrow("Falta VITE_API_URL");
  });

  it("deja construir en Render con la URL, y en local sin ella", () => {
    expect(() => comprobarUrlApi({ RENDER: "true", VITE_API_URL: "https://api.example" })).not.toThrow();
    expect(() => comprobarUrlApi({})).not.toThrow();
  });
});
