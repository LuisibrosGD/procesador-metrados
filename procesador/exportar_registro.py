"""Exporta un borrador de metrado registrado a Excel (valores, sin fórmulas)."""
from __future__ import annotations

from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Font

from procesador.excel_compat import compatible_con_excel
from procesador.limpieza import orden_codigo
from procesador.registro import FilaRegistro, PartidaCatalogo, calcular_parcial

_PROYECTO = "Edificio Multifamiliar Demo"
_ENCABEZADO = ["Ítem", "Descripción", "Und.", "Elemento", "Veces", "Largo", "Ancho", "Alto",
               "Parcial", "Total"]
_ORDEN_ESPECIALIDAD = ("Estructuras", "Arquitectura", "Instalaciones")
_FORMATO = "#,##0.00"
_ANCHOS = (10, 48, 7, 28, 8, 10, 10, 10, 12, 12)


def exportar_borrador(
    nombre: str, filas: list[FilaRegistro], catalogo: list[PartidaCatalogo]
) -> bytes:
    por_codigo = {p.codigo: p for p in catalogo}
    # especialidad -> codigo -> [(fila, parcial)]
    grupos: dict[str, dict[str, list[tuple[FilaRegistro, float]]]] = {}
    for fila in filas:
        partida = por_codigo.get(fila.codigo)
        if partida is None:
            continue
        try:
            parcial = calcular_parcial(partida.unidad, fila)
        except ValueError:
            continue
        grupos.setdefault(partida.especialidad, {}).setdefault(fila.codigo, []).append(
            (fila, parcial))

    otras = sorted(e for e in grupos if e not in _ORDEN_ESPECIALIDAD)
    especialidades = [e for e in _ORDEN_ESPECIALIDAD if e in grupos] + otras

    wb = Workbook()
    wb.remove(wb.active)
    for especialidad in especialidades or ["Sin especialidad"]:
        _hoja(wb, nombre, especialidad, grupos.get(especialidad, {}), por_codigo)
    _textos_literales(wb)
    buf = BytesIO()
    wb.save(buf)
    return compatible_con_excel(buf.getvalue())


def _hoja(wb, nombre, especialidad, partidas, por_codigo) -> None:
    ws = wb.create_sheet(_titulo_valido(especialidad))
    ws.append([_PROYECTO])
    ws.append([f"Metrado registrado: {nombre}"])
    ws.append([f"Especialidad: {especialidad}"])
    ws.append([])
    ws.append(_ENCABEZADO)
    for celda in ws[5]:
        celda.font = Font(bold=True)
    for i, ancho in enumerate(_ANCHOS):
        ws.column_dimensions[chr(ord("A") + i)].width = ancho
    for codigo in sorted(partidas, key=orden_codigo):
        partida = por_codigo[codigo]
        detalle = partidas[codigo]
        ws.append([codigo, partida.descripcion, partida.unidad, None, None, None, None, None,
                   None, sum(p for _, p in detalle)])
        ws.cell(ws.max_row, 10).number_format = _FORMATO
        for fila, parcial in detalle:
            ws.append([None, None, None, fila.elemento, fila.veces, fila.largo, fila.ancho,
                       fila.alto, parcial])
            for col in range(5, 10):
                ws.cell(ws.max_row, col).number_format = _FORMATO


def _titulo_valido(texto: str) -> str:
    limpio = "".join("_" if c in '[]:*?/\\' else c for c in texto).strip("'")
    return limpio[:31] or "Hoja"


def _textos_literales(wb: Workbook) -> None:
    """Un texto que empieza con '=' se guarda como texto, no como fórmula."""
    for ws in wb.worksheets:
        for fila in ws.iter_rows():
            for c in fila:
                if isinstance(c.value, str) and c.value.startswith("="):
                    c.data_type = "s"
