import type { Comparacion, Resultado, Version } from "../tipos";

export const comparacion: Comparacion = {
  nombre_anterior: "Entrega 1 – planos rev. A",
  total_anterior: 1000,
  total_nuevo: 1500,
  diferencia_soles: 500,
  porcentaje: 50,
  items: [
    {
      especialidad: "Estructuras", codigo: "02.01", descripcion: "Concreto en zapatas", unidad: "m³",
      estado: "aumentó", cantidad_anterior: 2, cantidad_nueva: 3, diferencia: 1, porcentaje: 50,
      parcial_anterior: 800, parcial_nuevo: 1200, diferencia_soles: 400,
    },
    {
      especialidad: "Arquitectura", codigo: "05.01", descripcion: "Muro de ladrillo", unidad: "m²",
      estado: "sin cambio", cantidad_anterior: 4, cantidad_nueva: 4, diferencia: 0, porcentaje: 0,
      parcial_anterior: 200, parcial_nuevo: 200, diferencia_soles: 0,
    },
  ],
};

export const resultado: Resultado = {
  id: 7,
  nombre: "Entrega de prueba",
  fecha: "2026-12-14T18:40:00-05:00",
  archivos: ["estructuras.xlsx"],
  costo_total: 1500,
  n_partidas: 2,
  costo_por_especialidad: [
    { especialidad: "Estructuras", costo: 1200 },
    { especialidad: "Arquitectura", costo: 300 },
  ],
  partidas: [
    {
      especialidad: "Estructuras", codigo: "02.01", descripcion: "Concreto en zapatas", unidad: "m³",
      cantidad: 3, precio_unitario: 400, parcial: 1200, n_filas: 2,
    },
    {
      especialidad: "Arquitectura", codigo: "05.01", descripcion: "Muro de ladrillo", unidad: "m²",
      cantidad: 4, precio_unitario: null, parcial: 300, n_filas: 1,
    },
  ],
  observaciones: [
    { archivo: "estructuras.xlsx", ubicacion: "Hoja 1", fila: 5, codigo: "02.01",
      nivel: "error", mensaje: "Cantidad vacía" },
    { archivo: "arquitectura.pdf", ubicacion: "Página 2", fila: null, codigo: null,
      nivel: "advertencia", mensaje: "Unidad corregida" },
  ],
  comparacion: null,
};

const version = (id: number, nombre: string, es_ejemplo: boolean): Version => ({
  id, nombre, es_ejemplo, fecha: "2026-12-14T10:00:00-05:00", n_partidas: 2, costo_total: 1500,
});

export const versiones: Version[] = [
  version(3, "Mi entrega", false),
  version(2, "Entrega 2 – planos rev. B", true),
  version(1, "Entrega 1 – planos rev. A", true),
];
