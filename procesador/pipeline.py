"""Proceso de punta a punta: leer, consolidar, presupuestar y comparar."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Literal
from zoneinfo import ZoneInfo

from procesador.comparacion import comparar
from procesador.consolidacion import consolidar
from procesador.lectura_excel import leer_excel
from procesador.lectura_pdf import leer_pdf
from procesador.modelos import (
    ArchivoEntrada,
    FilaMetrado,
    Observacion,
    PartidaPresupuesto,
    Resultado,
)
from procesador.presupuesto import leer_precios, presupuestar

RUTA_EJEMPLOS = Path(__file__).resolve().parent.parent / "datos_ejemplo"

_LECTORES = {".xlsx": leer_excel, ".pdf": leer_pdf}


def _leer_archivo(archivo: ArchivoEntrada) -> tuple[list[FilaMetrado], list[Observacion]]:
    extension = Path(archivo.nombre).suffix.lower()
    lector = _LECTORES.get(extension)
    if lector is None:
        return [], [Observacion(archivo.nombre, "", None, None, "error",
                                "Tipo de archivo no permitido (solo .xlsx y .pdf)")]
    try:
        return lector(archivo)
    except Exception as exc:
        return [], [Observacion(archivo.nombre, "", None, None, "error",
                                f"No se pudo abrir el archivo: {type(exc).__name__}")]


def procesar(
    archivos: list[ArchivoEntrada],
    precios: ArchivoEntrada,
    nombre: str,
    anterior: tuple[str, list[PartidaPresupuesto]] | None = None,
    fecha: datetime | None = None,
    filas_extra: tuple[list[FilaMetrado], list[Observacion]] | None = None,
    nombres_extra: list[str] | None = None,
) -> Resultado:
    filas: list[FilaMetrado] = []
    observaciones: list[Observacion] = []
    for archivo in archivos:
        f, o = _leer_archivo(archivo)
        filas.extend(f)
        observaciones.extend(o)
    if filas_extra is not None:
        filas.extend(filas_extra[0])
        observaciones.extend(filas_extra[1])

    consolidadas, obs_consolidacion = consolidar(filas)
    observaciones.extend(obs_consolidacion)

    lista_precios, obs_precios = leer_precios(precios)
    observaciones.extend(obs_precios)

    partidas, obs_presupuesto = presupuestar(consolidadas, lista_precios)
    observaciones.extend(obs_presupuesto)

    comparacion = comparar(anterior[1], partidas, anterior[0]) if anterior else None
    return Resultado(
        nombre=nombre,
        fecha=fecha or datetime.now(ZoneInfo("America/Lima")),
        archivos=[a.nombre for a in archivos] + list(nombres_extra or []),
        partidas=partidas,
        observaciones=observaciones,
        comparacion=comparacion,
    )


def archivos_ejemplo(revision: Literal["A", "B"]) -> list[ArchivoEntrada]:
    carpeta = RUTA_EJEMPLOS / f"rev_{revision}"
    return [ArchivoEntrada(ruta.name, ruta.read_bytes())
            for ruta in sorted(carpeta.iterdir()) if ruta.suffix in _LECTORES]


def precios_ejemplo() -> ArchivoEntrada:
    ruta = RUTA_EJEMPLOS / "precios.xlsx"
    return ArchivoEntrada(ruta.name, ruta.read_bytes())
