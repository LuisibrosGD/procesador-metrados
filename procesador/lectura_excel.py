"""Lectura de metrados desde un libro de Excel (.xlsx)."""
from __future__ import annotations

from io import BytesIO

import openpyxl

from procesador.lectura_tabla import especialidad_desde_nombre, leer_tabla
from procesador.limites import leer_hoja_acotada
from procesador.limpieza import normalizar_texto
from procesador.modelos import ArchivoEntrada, FilaMetrado, Observacion

# Hojas que solo tiene el Excel de resultados que descarga esta misma app.
_HOJAS_DEL_RESUMEN = {"Presupuesto", "Metrado consolidado"}
MSG_RESUMEN = (
    "Este archivo es un resumen generado por esta app, no un metrado: no se sumó "
    "para no contar el presupuesto dos veces. Sube los metrados originales; para "
    "comparar con esa versión, elígela en «Comparar con»."
)


def leer_excel(archivo: ArchivoEntrada) -> tuple[list[FilaMetrado], list[Observacion]]:
    """Lee todas las hojas del libro; una hoja inválida no detiene a las demás."""
    especialidad = especialidad_desde_nombre(archivo.nombre)
    libro = openpyxl.load_workbook(BytesIO(archivo.contenido), data_only=True, read_only=True)
    filas: list[FilaMetrado] = []
    observaciones: list[Observacion] = []
    try:
        if _HOJAS_DEL_RESUMEN <= set(libro.sheetnames):
            return [], [Observacion(archivo.nombre, "Libro", None, None, "error", MSG_RESUMEN)]
        for hoja in libro.worksheets:
            ubicacion = f"Hoja {normalizar_texto(hoja.title)}"
            crudas, o_lectura = leer_hoja_acotada(hoja, archivo.nombre, ubicacion)
            f, o = leer_tabla(crudas, archivo.nombre, ubicacion, especialidad)
            filas.extend(f)
            observaciones.extend(o_lectura)
            observaciones.extend(o)
    finally:
        libro.close()
    return filas, observaciones
