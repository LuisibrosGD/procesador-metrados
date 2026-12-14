"""Límites de lectura y lectura acotada de hojas de Excel."""
from __future__ import annotations

from procesador.limpieza import normalizar_texto
from procesador.modelos import Observacion

MAX_FILAS = 5000
MAX_COLUMNAS = 50
MAX_PAGINAS_PDF = 50
MAX_CANTIDAD = 1e9


def _recortar(fila: list[object]) -> list[object]:
    while fila and normalizar_texto(fila[-1]) == "":
        fila.pop()
    return fila


def leer_hoja_acotada(
    hoja, archivo: str, ubicacion: str
) -> tuple[list[list[object]], list[Observacion]]:
    """Lee las celdas de una hoja con tope de filas y columnas.

    Lo que queda fuera del tope se avisa con una observación: nada se pierde en silencio.
    """
    max_filas, max_columnas = MAX_FILAS, MAX_COLUMNAS
    crudas = [
        list(f) for f in hoja.iter_rows(
            max_row=max_filas + 1, max_col=max_columnas + 1, values_only=True)
    ]
    obs: list[Observacion] = []
    if len(crudas) > max_filas:
        if any(normalizar_texto(c) != "" for c in crudas[max_filas]):
            obs.append(Observacion(
                archivo, ubicacion, None, None, "error",
                f"La hoja tiene más de {max_filas:,} filas; "
                f"solo se leyeron las primeras {max_filas:,}"))
        crudas = crudas[:max_filas]
    if any(len(f) > max_columnas and normalizar_texto(f[max_columnas]) != "" for f in crudas):
        obs.append(Observacion(
            archivo, ubicacion, None, None, "advertencia",
            f"La hoja tiene más de {max_columnas} columnas; "
            f"solo se leyeron las primeras {max_columnas}"))
    return [_recortar(f[:max_columnas]) for f in crudas], obs
