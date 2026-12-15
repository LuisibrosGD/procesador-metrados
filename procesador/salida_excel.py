"""Escribe el libro de Excel de salida y lee de vuelta su hoja Presupuesto."""
from __future__ import annotations

import re
import unicodedata
from io import BytesIO

from openpyxl import Workbook, load_workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.chart.axis import ChartLines
from openpyxl.chart.label import DataLabelList
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.drawing.line import LineProperties
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from procesador.excel_compat import compatible_con_excel
from procesador.modelos import PartidaPresupuesto, Resultado

PROYECTO = "Edificio Multifamiliar Demo"
FORMATO_NUM = "#,##0.00"
FORMATO_PCT = '0.00"%"'
FORMATO_SOLES = '"S/ "#,##0.00'
FORMATO_FRACCION = "0.0%"
FORMATO_EJE = "#,##0"
LINEA_SUAVE = Border(bottom=Side(style="thin", color="D5DDE0"))
LINEA_TOTAL = Border(top=Side(style="medium", color="1F4E78"))
COLOR_ACENTO = "1F4E78"
RELLENO_ENCABEZADO = PatternFill("solid", fgColor=COLOR_ACENTO)
FUENTE_ENCABEZADO = Font(bold=True, color="FFFFFF")
RELLENO_SUBTOTAL = PatternFill("solid", fgColor="DDEBF7")
RELLENOS_NIVEL = {
    "info": PatternFill("solid", fgColor="E7E6E6"),
    "advertencia": PatternFill("solid", fgColor="FFE699"),
    "error": PatternFill("solid", fgColor="F4B6B6"),
}
VERDE = "2E7D32"
ROJO = "C00000"

COLUMNAS_PRESUPUESTO = ["Especialidad", "Código", "Descripción", "Und.", "Cantidad",
                        "P.U. (S/)", "Parcial (S/)", "Filas origen"]
TEXTO_TOTAL = "COSTO DIRECTO TOTAL"


def nombre_archivo_salida(resultado: Resultado) -> str:
    texto = unicodedata.normalize("NFKD", resultado.nombre)
    texto = texto.encode("ascii", "ignore").decode("ascii").lower()
    slug = re.sub(r"[^a-z0-9]+", "-", texto).strip("-") or "version"
    return f"resumen_{slug}_{resultado.fecha:%Y-%m-%d}.xlsx"


# ---------------------------------------------------------------- utilidades

def _encabezado(ws: Worksheet, fila: int, titulos: list[str], col_ini: int = 1) -> None:
    for i, titulo in enumerate(titulos):
        c = ws.cell(row=fila, column=col_ini + i, value=titulo)
        c.fill = RELLENO_ENCABEZADO
        c.font = FUENTE_ENCABEZADO
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def _anchos(ws: Worksheet, anchos: list[float]) -> None:
    for i, ancho in enumerate(anchos, start=1):
        ws.column_dimensions[get_column_letter(i)].width = ancho


def _formato(ws: Worksheet, fila: int, columnas: list[int], formato: str = FORMATO_NUM) -> None:
    for col in columnas:
        ws.cell(row=fila, column=col).number_format = formato


def _tabla(ws: Worksheet, titulos: list[str], anchos: list[float]) -> None:
    """Prepara una hoja con una sola tabla que empieza en A1."""
    _encabezado(ws, 1, titulos)
    _anchos(ws, anchos)
    ws.freeze_panes = "A2"
    ws.print_title_rows = "1:1"
    _imprimible(ws)


def _imprimible(ws: Worksheet, una_pagina: bool = False) -> None:
    """A4 horizontal, ajustado al ancho de la página (y al alto, si `una_pagina`)."""
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 1 if una_pagina else 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_options.horizontalCentered = True


def _grafico_barras(ws: Worksheet, titulo: str, cats: Reference, datos: Reference,
                    ancla: str, horizontal: bool = False, ancho: float = 18) -> None:
    g = BarChart()
    g.type = "bar" if horizontal else "col"
    g.title = titulo
    g.title.overlay = False
    g.legend = None
    g.varyColors = False
    g.gapWidth = 60
    g.add_data(datos, titles_from_data=True)
    g.set_categories(cats)
    serie = g.series[0]
    serie.graphicalProperties.solidFill = COLOR_ACENTO
    serie.graphicalProperties.line.solidFill = COLOR_ACENTO
    # Solo el monto en cada barra; Excel pone nombre de serie y categoría si no se le dice.
    g.dataLabels = DataLabelList(showVal=True, showSerName=False, showCatName=False,
                                 showLegendKey=False, showPercent=False, showBubbleSize=False,
                                 dLblPos="outEnd")
    g.y_axis.numFmt = FORMATO_EJE
    # Líneas guía grises y finas, para que no tapen los montos.
    g.y_axis.majorGridlines = ChartLines(spPr=GraphicalProperties(ln=LineProperties(solidFill="D9D9D9")))
    g.x_axis.delete = False
    g.y_axis.delete = False
    if horizontal:
        # Las filas vienen de mayor a menor: así la primera queda arriba y los montos abajo.
        g.x_axis.scaling.orientation = "maxMin"
        g.y_axis.crosses = "max"
    g.width, g.height = ancho, 9
    ws.add_chart(g, ancla)


# ------------------------------------------------------------------- hojas

def _hoja_resumen(ws: Worksheet, r: Resultado) -> None:
    ws.sheet_view.showGridLines = False
    ws["A1"] = f"{PROYECTO} – Resumen de metrado y presupuesto"
    ws["A1"].font = Font(bold=True, size=14, color=COLOR_ACENTO)
    ws.row_dimensions[1].height = 22
    cabecera = [("Proyecto", PROYECTO), ("Versión", r.nombre),
                ("Fecha", f"{r.fecha:%d/%m/%Y %H:%M}"),
                ("Archivos procesados", ", ".join(r.archivos) or "(ninguno)")]
    for i, (k, v) in enumerate(cabecera, start=2):
        ws.cell(row=i, column=1, value=k).font = Font(bold=True)
        ws.cell(row=i, column=2, value=v)

    fila0 = 8
    seccion = Font(bold=True, size=12, color=COLOR_ACENTO)
    ws.cell(row=fila0 - 1, column=1, value="Costo por especialidad").font = seccion
    _encabezado(ws, fila0, ["Especialidad", "Costo (S/)", "% del total"])
    costos = r.costo_por_especialidad()
    for i, (esp, costo) in enumerate(costos.items(), start=fila0 + 1):
        ws.cell(row=i, column=1, value=esp)
        ws.cell(row=i, column=2, value=costo).number_format = FORMATO_SOLES
        if r.costo_total:
            ws.cell(row=i, column=3, value=costo / r.costo_total).number_format = FORMATO_FRACCION
        for col in (1, 2, 3):
            ws.cell(row=i, column=col).border = LINEA_SUAVE
    total = fila0 + len(costos) + 1
    for col, valor, formato in ((1, TEXTO_TOTAL, None), (2, r.costo_total, FORMATO_SOLES),
                                (3, 1 if r.costo_total else None, FORMATO_FRACCION)):
        c = ws.cell(row=total, column=col, value=valor)
        c.font, c.fill, c.border = Font(bold=True), RELLENO_SUBTOTAL, LINEA_TOTAL
        if formato:
            c.number_format = formato

    top = sorted(r.partidas, key=lambda p: p.parcial, reverse=True)[:10]
    ws.cell(row=fila0 - 1, column=5, value="Las 10 partidas de mayor costo").font = seccion
    _encabezado(ws, fila0, ["Código", "Descripción", "Parcial (S/)"], col_ini=5)
    for i, p in enumerate(top, start=fila0 + 1):
        ws.cell(row=i, column=5, value=p.codigo).alignment = Alignment(horizontal="center")
        ws.cell(row=i, column=6, value=p.descripcion)
        ws.cell(row=i, column=7, value=p.parcial).number_format = FORMATO_SOLES
        for col in (5, 6, 7):
            ws.cell(row=i, column=col).border = LINEA_SUAVE
    _anchos(ws, [24, 18, 12, 3, 10, 58, 16])
    _imprimible(ws, una_pagina=True)

    if costos:
        _grafico_barras(
            ws, "Costo por especialidad (S/)",
            Reference(ws, min_col=1, min_row=fila0 + 1, max_row=fila0 + len(costos)),
            Reference(ws, min_col=2, min_row=fila0, max_row=fila0 + len(costos)),
            f"A{fila0 + 13}", ancho=12.5)
    if top:
        _grafico_barras(
            ws, "Las 10 partidas de mayor costo (S/)",
            Reference(ws, min_col=5, min_row=fila0 + 1, max_row=fila0 + len(top)),
            Reference(ws, min_col=7, min_row=fila0, max_row=fila0 + len(top)),
            f"F{fila0 + 13}", horizontal=True, ancho=16)


def _hoja_presupuesto(ws: Worksheet, r: Resultado) -> None:
    _tabla(ws, COLUMNAS_PRESUPUESTO, [18, 12, 46, 8, 14, 14, 16, 12])
    grupos: dict[str, list[PartidaPresupuesto]] = {}
    for p in r.partidas:
        grupos.setdefault(p.especialidad, []).append(p)
    fila = 2
    for esp, partidas in grupos.items():
        for p in partidas:
            valores = [p.especialidad, p.codigo, p.descripcion, p.unidad, p.cantidad,
                       p.precio_unitario, p.parcial, p.n_filas]
            for col, v in enumerate(valores, start=1):
                ws.cell(row=fila, column=col, value=v)
            _formato(ws, fila, [5, 6, 7])
            fila += 1
        _fila_total(ws, fila, f"Subtotal {esp}", sum(p.parcial for p in partidas), RELLENO_SUBTOTAL)
        fila += 1
    _fila_total(ws, fila, TEXTO_TOTAL, r.costo_total, RELLENO_ENCABEZADO, FUENTE_ENCABEZADO)
    ws.auto_filter.ref = f"A1:H{fila}"


def _fila_total(ws: Worksheet, fila: int, texto: str, valor: float,
                relleno: PatternFill, fuente: Font | None = None) -> None:
    ws.cell(row=fila, column=3, value=texto)
    ws.cell(row=fila, column=7, value=valor)
    _formato(ws, fila, [7])
    for col in range(1, 9):
        c = ws.cell(row=fila, column=col)
        c.fill = relleno
        c.font = fuente or Font(bold=True)


def _hoja_consolidado(ws: Worksheet, r: Resultado) -> None:
    _tabla(ws, ["Especialidad", "Código", "Descripción", "Und.", "Cantidad", "Filas origen"],
           [18, 12, 46, 8, 14, 12])
    for i, p in enumerate(r.partidas, start=2):
        for col, v in enumerate([p.especialidad, p.codigo, p.descripcion, p.unidad,
                                 p.cantidad, p.n_filas], start=1):
            ws.cell(row=i, column=col, value=v)
        _formato(ws, i, [5])
    ws.auto_filter.ref = f"A1:F{max(r.n_partidas + 1, 1)}"


def _hoja_observaciones(ws: Worksheet, r: Resultado) -> None:
    _tabla(ws, ["Archivo", "Hoja/Página", "Fila", "Código", "Nivel", "Mensaje"],
           [28, 18, 8, 12, 14, 80])
    for i, o in enumerate(r.observaciones, start=2):
        for col, v in enumerate([o.archivo, o.ubicacion, o.fila, o.codigo, o.nivel, o.mensaje],
                                start=1):
            ws.cell(row=i, column=col, value=v)
        ws.cell(row=i, column=5).fill = RELLENOS_NIVEL[o.nivel]
    ws.auto_filter.ref = f"A1:F{max(len(r.observaciones) + 1, 1)}"


def _hoja_comparacion(ws: Worksheet, r: Resultado) -> None:
    comp = r.comparacion
    titulos = ["Especialidad", "Código", "Descripción", "Und.", "Estado", "Cantidad anterior",
               "Cantidad nueva", "Diferencia", "Cambio (%)", "Parcial anterior (S/)",
               "Parcial nuevo (S/)", "Diferencia (S/)"]
    _tabla(ws, titulos, [18, 12, 40, 8, 12, 14, 14, 14, 12, 18, 18, 16])
    items = sorted(comp.items, key=lambda it: abs(it.diferencia_soles), reverse=True)
    for i, it in enumerate(items, start=2):
        valores = [it.especialidad, it.codigo, it.descripcion, it.unidad, it.estado,
                   it.cantidad_anterior, it.cantidad_nueva, it.diferencia, it.porcentaje,
                   it.parcial_anterior, it.parcial_nuevo, it.diferencia_soles]
        for col, v in enumerate(valores, start=1):
            ws.cell(row=i, column=col, value=v)
        _formato(ws, i, [6, 7, 8, 10, 11, 12])
        _formato(ws, i, [9], FORMATO_PCT)
        if it.diferencia_soles != 0:
            color = VERDE if it.diferencia_soles < 0 else ROJO
            ws.cell(row=i, column=12).font = Font(color=color, bold=True)
    fin = len(items) + 1
    ws.auto_filter.ref = f"A1:L{fin}"
    fila = fin + 2
    ws.cell(row=fila, column=3, value=f"Comparado con: {comp.nombre_anterior}").font = Font(bold=True)
    for k, (texto, valor, fmt) in enumerate([
            ("Costo anterior (S/)", comp.total_anterior, FORMATO_NUM),
            ("Costo nuevo (S/)", comp.total_nuevo, FORMATO_NUM),
            ("Variación (S/)", comp.diferencia_soles, FORMATO_NUM),
            ("Variación (%)", comp.porcentaje, FORMATO_PCT)], start=1):
        ws.cell(row=fila + k, column=3, value=texto)
        c = ws.cell(row=fila + k, column=4, value=valor)
        c.number_format = fmt
    if items:
        n = min(10, len(items))
        _grafico_barras(
            ws, "Mayor variación en soles (top 10)",
            Reference(ws, min_col=2, min_row=2, max_row=n + 1),
            Reference(ws, min_col=12, min_row=1, max_row=n + 1),
            "N2", horizontal=True)


# ---------------------------------------------------------------- interfaz

def escribir_excel(resultado: Resultado) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Resumen"
    _hoja_resumen(ws, resultado)
    _hoja_presupuesto(wb.create_sheet("Presupuesto"), resultado)
    _hoja_consolidado(wb.create_sheet("Metrado consolidado"), resultado)
    _hoja_observaciones(wb.create_sheet("Observaciones"), resultado)
    if resultado.comparacion is not None:
        _hoja_comparacion(wb.create_sheet("Comparación"), resultado)
    _textos_literales(wb)
    buf = BytesIO()
    wb.save(buf)
    return compatible_con_excel(buf.getvalue())


def _textos_literales(wb: Workbook) -> None:
    """Un texto que empieza con '=' se guarda como texto, no como fórmula."""
    for ws in wb.worksheets:
        for fila in ws.iter_rows():
            for c in fila:
                if isinstance(c.value, str) and c.value.startswith("="):
                    c.data_type = "s"


def leer_presupuesto_excel(contenido: bytes) -> list[PartidaPresupuesto]:
    wb = load_workbook(BytesIO(contenido), data_only=True)
    if "Presupuesto" not in wb.sheetnames:
        raise ValueError("El archivo no tiene la hoja Presupuesto")
    partidas = []
    for fila in wb["Presupuesto"].iter_rows(min_row=2, values_only=True):
        esp, codigo, desc, und, cant, pu, parcial, n = (list(fila) + [None] * 8)[:8]
        if not esp or codigo is None:  # subtotales y total
            continue
        partidas.append(PartidaPresupuesto(
            especialidad=str(esp), codigo=str(codigo), descripcion=str(desc or ""),
            unidad=str(und or ""), cantidad=float(cant or 0),
            precio_unitario=None if pu is None else float(pu),
            parcial=float(parcial or 0), n_filas=int(n or 0)))
    return partidas
