import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react()],
  server: { port: 5173, strictPort: true },
  test: {
    environment: "jsdom",
    setupFiles: ["./src/__tests__/preparacion.ts"],
    include: ["src/**/*.test.{ts,tsx}"],
    css: true, // sin esto `base.css?raw` llega vacío a la prueba de contraste
  },
});
