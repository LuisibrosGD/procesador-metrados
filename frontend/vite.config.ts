import react from "@vitejs/plugin-react";
import { loadEnv } from "vite";
import { defineConfig } from "vitest/config";
import { comprobarUrlApi } from "./src/entorno.ts";

export default defineConfig(({ command, mode }) => {
  // Con prefijo "" incluye las variables del sistema, como RENDER.
  if (command === "build") comprobarUrlApi(loadEnv(mode, ".", ""));
  return {
    plugins: [react()],
    server: { port: 5173, strictPort: true },
    test: {
      environment: "jsdom",
      setupFiles: ["./src/__tests__/preparacion.ts"],
      include: ["src/**/*.test.{ts,tsx}"],
      css: true, // sin esto `base.css?raw` llega vacío a la prueba de contraste
    },
  };
});
