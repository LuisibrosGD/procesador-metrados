// Reflejan el JSON de la API (api/esquemas.py, api/db.py, api/registro.py y procesador/modelos.py).

export type Nivel = "info" | "advertencia" | "error";
export type Estado = "nueva" | "eliminada" | "sin cambio" | "aumentó" | "disminuyó";
export type Medida = "largo" | "ancho" | "alto" | "cantidad";

/** Elemento de `GET /versiones`. */
export interface Version {
  id: number;
  nombre: string;
  fecha: string;
  n_partidas: number;
  costo_total: number;
  es_ejemplo: boolean;
}

export interface PartidaPresupuesto {
  especialidad: string;
  codigo: string;
  descripcion: string;
  unidad: string;
  cantidad: number;
  precio_unitario: number | null;
  parcial: number;
  n_filas: number;
}

export interface Observacion {
  archivo: string;
  ubicacion: string;
  fila: number | null;
  codigo: string | null;
  nivel: Nivel;
  mensaje: string;
}

export interface ItemComparacion {
  especialidad: string;
  codigo: string;
  descripcion: string;
  unidad: string;
  estado: Estado;
  cantidad_anterior: number;
  cantidad_nueva: number;
  diferencia: number;
  porcentaje: number | null;
  parcial_anterior: number;
  parcial_nuevo: number;
  diferencia_soles: number;
}

export interface Comparacion {
  items: ItemComparacion[];
  total_anterior: number;
  total_nuevo: number;
  diferencia_soles: number;
  porcentaje: number | null;
  nombre_anterior: string;
}

export interface CostoEspecialidad {
  especialidad: string;
  costo: number;
}

export interface Resultado {
  id: number;
  nombre: string;
  fecha: string;
  archivos: string[];
  costo_total: number;
  n_partidas: number;
  costo_por_especialidad: CostoEspecialidad[];
  partidas: PartidaPresupuesto[];
  observaciones: Observacion[];
  comparacion: Comparacion | null;
}

export interface PartidaCatalogo {
  codigo: string;
  descripcion: string;
  unidad: string;
  precio_unitario: number;
  especialidad: string;
}

export interface BorradorResumen {
  id: number;
  nombre: string;
  n_filas: number;
  modificado: string;
  es_ejemplo: boolean;
}

/** Fila guardada. Los datos de la partida son `null` si ya no está en el catálogo. */
export interface FilaRegistro {
  id: number;
  codigo: string;
  descripcion: string | null;
  unidad: string | null;
  especialidad: string | null;
  elemento: string;
  veces: number;
  largo: number | null;
  ancho: number | null;
  alto: number | null;
  cantidad: number | null;
  parcial: number | null;
}

export interface Borrador {
  id: number;
  nombre: string;
  es_ejemplo: boolean;
  modificado: string;
  filas: FilaRegistro[];
}

/** Cuerpo para agregar o editar una fila. */
export interface FilaEntrada {
  codigo: string;
  elemento: string;
  veces: number;
  largo?: number | null;
  ancho?: number | null;
  alto?: number | null;
  cantidad?: number | null;
}
