from datetime import datetime
from io import BytesIO

import pytest
from openpyxl import load_workbook

from procesador.modelos import (
    Comparacion, ItemComparacion, Observacion, PartidaPresupuesto, Resultado,
)
from procesador.salida_excel import (
    escribir_excel, leer_presupuesto_excel, nombre_archivo_salida,
)


def _partidas():
    return [
        PartidaPresupuesto("Estructuras", "01.01", "Concreto f'c=210", "m3", 12.345, 350.5, 4327.0, 3),
        PartidaPresupuesto("Estructuras", "01.02", "Acero corrugado", "kg", 1500.0, None, 0.0, 2),
        PartidaPresupuesto("Arquitectura", "02.01", "Muro de ladrillo", "m2", 80.0, 45.0, 3600.0, 1),
    ]


def _comparacion():
    items = [
        ItemComparacion("Estructuras", "01.01", "Concreto", "m3", "aumentó", 10, 12, 2, 20.0, 3000.0, 3600.0, 600.0),
        ItemComparacion("Arquitectura", "02.01", "Muro", "m2", "disminuyó", 90, 80, -10, -11.1, 4050.0, 3600.0, -450.0),
    ]
    return Comparacion(items, 7050.0, 7200.0, 150.0, 2.13, "Entrega 1")


def _resultado(partidas=None, comparacion=None):
    return Resultado(
        nombre="Entrega 2 – planos rev. B",
        fecha=datetime(2026, 12, 14, 10, 30),
        archivos=["a.xlsx", "b.pdf"],
        partidas=_partidas() if partidas is None else partidas,
        observaciones=[
            Observacion("a.xlsx", "Hoja1", 3, "01.01", "info", "ok"),
            Observacion("a.xlsx", "Hoja1", 4, None, "advertencia", "ojo"),
            Observacion("b.pdf", "pág. 1", None, "02.01", "error", "mal"),
        ],
        comparacion=comparacion,
    )


def _abrir(r):
    return load_workbook(BytesIO(escribir_excel(r)))


def test_hojas_en_orden():
    assert _abrir(_resultado()).sheetnames == [
        "Resumen", "Presupuesto", "Metrado consolidado", "Observaciones"]
    assert _abrir(_resultado(comparacion=_comparacion())).sheetnames[-1] == "Comparación"


def test_total_presupuesto():
    r = _resultado()
    ws = _abrir(r)["Presupuesto"]
    assert [c.value for c in ws[1]] == [
        "Especialidad", "Código", "Descripción", "Und.", "Cantidad",
        "P.U. (S/)", "Parcial (S/)", "Filas origen"]
    filas = [row for row in ws.iter_rows(values_only=True) if row[2] == "COSTO DIRECTO TOTAL"]
    assert len(filas) == 1
    assert filas[0][6] == pytest.approx(r.costo_total)


def test_graficos():
    wb = _abrir(_resultado())
    assert len(wb["Resumen"]._charts) == 2
    wb = _abrir(_resultado(comparacion=_comparacion()))
    assert len(wb["Comparación"]._charts) == 1


def test_sin_partidas_no_falla():
    wb = _abrir(_resultado(partidas=[]))
    assert wb.sheetnames[0] == "Resumen"
    assert len(wb["Resumen"]._charts) == 0
    wb = _abrir(_resultado(partidas=[], comparacion=Comparacion([], 0, 0, 0, None, "x")))
    assert len(wb["Comparación"]._charts) == 0


def test_nombre_archivo_ascii():
    assert nombre_archivo_salida(_resultado()) == "resumen_entrega-2-planos-rev-b_2026-12-14.xlsx"


def test_ida_y_vuelta():
    r = _resultado()
    leidas = leer_presupuesto_excel(escribir_excel(r))
    assert leidas == r.partidas
    assert leidas[1].precio_unitario is None


def test_falta_hoja_presupuesto():
    from openpyxl import Workbook
    buf = BytesIO()
    Workbook().save(buf)
    with pytest.raises(ValueError, match="no tiene la hoja Presupuesto"):
        leer_presupuesto_excel(buf.getvalue())


def test_colores_observaciones_y_diferencia():
    wb = _abrir(_resultado(comparacion=_comparacion()))
    obs = wb["Observaciones"]
    rellenos = [obs.cell(row=i, column=5).fill.fgColor.rgb for i in (2, 3, 4)]
    assert len(set(rellenos)) == 3
    comp = wb["Comparación"]
    col = [c.value for c in comp[1]].index("Diferencia (S/)") + 1
    assert comp.cell(row=2, column=col).font.color.rgb.endswith("C00000")
    assert comp.cell(row=3, column=col).font.color.rgb.endswith("2E7D32")


def test_texto_con_igual_no_es_formula():
    r = Resultado('=HYPERLINK("http://x","y")', datetime(2026, 12, 1), ["a.xlsx"],
                  _partidas(), [])
    wb = load_workbook(BytesIO(escribir_excel(r)))
    celdas = [c for fila in wb["Resumen"].iter_rows() for c in fila
              if isinstance(c.value, str) and c.value.startswith("=HYPERLINK")]
    assert celdas and all(c.data_type == "s" for c in celdas)


def test_resumen_con_soles_porcentaje_y_listo_para_imprimir():
    r = _resultado()
    ws = _abrir(r)["Resumen"]
    assert [ws.cell(row=8, column=c).value for c in (1, 2, 3)] == ["Especialidad", "Costo (S/)", "% del total"]
    assert ws["B9"].number_format == '"S/ "#,##0.00'
    porcentajes = [ws.cell(row=f, column=3).value for f in (9, 10)]
    assert sum(porcentajes) == pytest.approx(1)
    assert ws["A11"].value == "COSTO DIRECTO TOTAL" and ws["C11"].value == 1
    assert [ws.cell(row=8, column=c).value for c in (5, 6, 7)] == ["Código", "Descripción", "Parcial (S/)"]
    assert ws["E9"].value == "01.01" and ws["G9"].number_format == '"S/ "#,##0.00'
    assert ws.sheet_view.showGridLines is False
    assert ws.page_setup.orientation == "landscape"
    assert ws.column_dimensions["F"].width >= 50


def test_graficos_de_un_color_y_top10_de_mayor_a_menor():
    ws = _abrir(_resultado())["Resumen"]
    columnas, top = ws._charts
    assert top.type == "bar" and top.x_axis.scaling.orientation == "maxMin"
    for g in (columnas, top):
        assert g.varyColors is False
        assert g.y_axis.numFmt.formatCode == "#,##0"
        assert "1F4E78" in str(g.series[0].graphicalProperties.solidFill.srgbClr)


def test_sin_total_no_divide_entre_cero():
    p = PartidaPresupuesto("Estructuras", "01.01", "x", "m3", 1, None, 0.0, 1)
    ws = _abrir(_resultado(partidas=[p]))["Resumen"]
    assert ws["C9"].value is None
