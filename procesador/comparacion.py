"""Comparación de dos versiones de partidas presupuestadas."""
from __future__ import annotations

import pandas as pd

from procesador.limpieza import orden_codigo
from procesador.modelos import Comparacion, ItemComparacion, PartidaPresupuesto

UMBRAL_CAMBIO = 0.01
_CLAVE = ["especialidad", "codigo", "unidad"]


def _tabla(partidas: list[PartidaPresupuesto]) -> pd.DataFrame:
    return pd.DataFrame(
        [(p.especialidad, p.codigo, p.unidad, p.descripcion, p.cantidad, p.parcial) for p in partidas],
        columns=_CLAVE + ["descripcion", "cantidad", "parcial"],
    )


def _porcentaje(diferencia: float, anterior: float) -> float | None:
    return None if anterior == 0 else diferencia / anterior * 100


def comparar(
    anteriores: list[PartidaPresupuesto],
    nuevas: list[PartidaPresupuesto],
    nombre_anterior: str,
) -> Comparacion:
    union = _tabla(anteriores).merge(
        _tabla(nuevas), on=_CLAVE, how="outer", suffixes=("_ant", "_nue"), indicator="origen"
    )

    items: list[ItemComparacion] = []
    for fila in union.itertuples(index=False):
        cant_ant = 0.0 if pd.isna(fila.cantidad_ant) else float(fila.cantidad_ant)
        cant_nue = 0.0 if pd.isna(fila.cantidad_nue) else float(fila.cantidad_nue)
        parcial_ant = 0.0 if pd.isna(fila.parcial_ant) else float(fila.parcial_ant)
        parcial_nue = 0.0 if pd.isna(fila.parcial_nue) else float(fila.parcial_nue)
        descripcion = fila.descripcion_nue if not pd.isna(fila.descripcion_nue) else fila.descripcion_ant

        diferencia = cant_nue - cant_ant
        if fila.origen == "right_only":
            estado = "nueva"
        elif fila.origen == "left_only":
            estado = "eliminada"
        elif abs(diferencia) < UMBRAL_CAMBIO:
            estado = "sin cambio"
        elif diferencia > 0:
            estado = "aumentó"
        else:
            estado = "disminuyó"

        dif_soles = parcial_nue - parcial_ant
        items.append(
            ItemComparacion(
                especialidad=str(fila.especialidad),
                codigo=str(fila.codigo),
                descripcion=str(descripcion),
                unidad=str(fila.unidad),
                estado=estado,
                cantidad_anterior=cant_ant,
                cantidad_nueva=cant_nue,
                diferencia=diferencia,
                porcentaje=_porcentaje(dif_soles, parcial_ant),
                parcial_anterior=parcial_ant,
                parcial_nuevo=parcial_nue,
                diferencia_soles=dif_soles,
            )
        )

    items.sort(key=lambda i: (-abs(i.diferencia_soles), i.especialidad, orden_codigo(i.codigo)))

    total_anterior = float(sum(p.parcial for p in anteriores))
    total_nuevo = float(sum(p.parcial for p in nuevas))
    diferencia_total = total_nuevo - total_anterior
    return Comparacion(
        items=items,
        total_anterior=total_anterior,
        total_nuevo=total_nuevo,
        diferencia_soles=diferencia_total,
        porcentaje=_porcentaje(diferencia_total, total_anterior),
        nombre_anterior=nombre_anterior,
    )
