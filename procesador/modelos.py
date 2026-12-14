"""Dataclasses compartidas por todo el motor."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

Nivel = Literal["info", "advertencia", "error"]


@dataclass
class ArchivoEntrada:
    nombre: str
    contenido: bytes


@dataclass
class Observacion:
    archivo: str
    ubicacion: str
    fila: int | None
    codigo: str | None
    nivel: Nivel
    mensaje: str


@dataclass
class FilaMetrado:
    especialidad: str
    codigo: str
    descripcion: str
    unidad: str
    cantidad: float
    archivo: str
    ubicacion: str
    fila: int


@dataclass
class PartidaConsolidada:
    especialidad: str
    codigo: str
    descripcion: str
    unidad: str
    cantidad: float
    n_filas: int


@dataclass
class Precio:
    codigo: str
    descripcion: str
    unidad: str
    precio_unitario: float


@dataclass
class PartidaPresupuesto:
    especialidad: str
    codigo: str
    descripcion: str
    unidad: str
    cantidad: float
    precio_unitario: float | None
    parcial: float
    n_filas: int


@dataclass
class ItemComparacion:
    especialidad: str
    codigo: str
    descripcion: str
    unidad: str
    estado: str
    cantidad_anterior: float
    cantidad_nueva: float
    diferencia: float
    porcentaje: float | None
    parcial_anterior: float
    parcial_nuevo: float
    diferencia_soles: float


@dataclass
class Comparacion:
    items: list[ItemComparacion]
    total_anterior: float
    total_nuevo: float
    diferencia_soles: float
    porcentaje: float | None
    nombre_anterior: str


@dataclass
class Resultado:
    nombre: str
    fecha: datetime
    archivos: list[str]
    partidas: list[PartidaPresupuesto]
    observaciones: list[Observacion]
    comparacion: Comparacion | None = None

    @property
    def costo_total(self) -> float:
        return sum(p.parcial for p in self.partidas)

    @property
    def n_partidas(self) -> int:
        return len(self.partidas)

    def costo_por_especialidad(self) -> dict[str, float]:
        costos: dict[str, float] = {}
        for p in self.partidas:
            costos[p.especialidad] = costos.get(p.especialidad, 0.0) + p.parcial
        return costos
