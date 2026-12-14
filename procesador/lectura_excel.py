"""Lectura de metrados desde un libro de Excel (.xlsx)."""
from __future__ import annotations

from io import BytesIO

import openpyxl

from procesador.lectura_tabla import especialidad_desde_nombre, leer_tabla
from procesador.modelos import ArchivoEntrada, FilaMetrado, Observacion


def leer_excel(archivo: ArchivoEntrada) -> tuple[list[FilaMetrado], list[Observacion]]:
    """Lee todas las hojas del libro; una hoja inválida no detiene a las demás."""
    especialidad = especialidad_desde_nombre(archivo.nombre)
    libro = openpyxl.load_workbook(BytesIO(archivo.contenido), data_only=True, read_only=True)
    filas: list[FilaMetrado] = []
    observaciones: list[Observacion] = []
    try:
        for hoja in libro.worksheets:
            crudas = [list(f) for f in hoja.iter_rows(values_only=True)]
            f, o = leer_tabla(crudas, archivo.nombre, f"Hoja {hoja.title}", especialidad)
            filas.extend(f)
            observaciones.extend(o)
    finally:
        libro.close()
    return filas, observaciones
