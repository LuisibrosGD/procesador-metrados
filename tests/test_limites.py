"""Límites de lectura, cantidades fuera de rango y texto saneado (revisión final)."""
from io import BytesIO

import openpyxl

from procesador import limites
from procesador.consolidacion import consolidar
from procesador.lectura_excel import leer_excel
from procesador.lectura_pdf import leer_pdf
from procesador.lectura_tabla import leer_tabla
from procesador.limpieza import convertir_numero, normalizar_texto, orden_codigo
from procesador.modelos import ArchivoEntrada, FilaMetrado
from procesador.presupuesto import leer_precios

ENC = ["Item", "Descripción", "Und", "Metrado"]


def _xlsx(filas, nombre="metrado_x.xlsx") -> ArchivoEntrada:
    wb = openpyxl.Workbook()
    for f in filas:
        wb.active.append(f)
    buf = BytesIO()
    wb.save(buf)
    return ArchivoEntrada(nombre, buf.getvalue())


def test_excel_tope_de_filas(monkeypatch):
    monkeypatch.setattr(limites, "MAX_FILAS", 10)
    filas = [ENC] + [[f"01.{i:02d}", "Concreto", "m³", 1] for i in range(1, 30)]
    resultado, obs = leer_excel(_xlsx(filas))
    assert len(resultado) == 9  # encabezado + 9 partidas dentro de las 10 filas
    errores = [o for o in obs if o.nivel == "error"]
    assert len(errores) == 1 and "más de 10 filas" in errores[0].mensaje


def test_excel_bajo_el_tope_no_avisa(monkeypatch):
    monkeypatch.setattr(limites, "MAX_FILAS", 10)
    filas = [ENC] + [[f"01.{i:02d}", "Concreto", "m³", 1] for i in range(1, 10)]
    resultado, obs = leer_excel(_xlsx(filas))
    assert len(resultado) == 9 and obs == []


def test_excel_tope_de_columnas(monkeypatch):
    monkeypatch.setattr(limites, "MAX_COLUMNAS", 6)
    relleno = [None, None]
    filas = [ENC + relleno + ["extra"], ["01.01", "Concreto", "m³", 5] + relleno + ["dato"]]
    resultado, obs = leer_excel(_xlsx(filas))
    assert len(resultado) == 1
    assert [o.nivel for o in obs] == ["advertencia"]
    assert "más de 6 columnas" in obs[0].mensaje


def test_precios_tope_de_filas(monkeypatch):
    monkeypatch.setattr(limites, "MAX_FILAS", 5)
    filas = [["Código", "Descripción", "Unidad", "Precio"]] + [
        [f"01.{i:02d}", "x", "m3", 10] for i in range(1, 20)]
    precios, obs = leer_precios(_xlsx(filas, "precios.xlsx"))
    assert len(precios) == 4
    assert any(o.nivel == "error" and "más de 5 filas" in o.mensaje for o in obs)


def test_pdf_tope_de_paginas(monkeypatch):
    from fpdf import FPDF
    monkeypatch.setattr(limites, "MAX_PAGINAS_PDF", 2)
    pdf = FPDF()
    for _ in range(4):
        pdf.add_page()
        pdf.set_font("Helvetica", size=10)
        pdf.cell(0, 8, "Hola", new_x="LMARGIN", new_y="NEXT")
    _, obs = leer_pdf(ArchivoEntrada("metrado_x.pdf", bytes(pdf.output())))
    assert any(o.nivel == "error" and "4 páginas" in o.mensaje for o in obs)


def test_detalle_sin_codigo_con_total_no_se_pierde():
    filas = [
        ["Item", "Descripción", "Und", "Parcial", "Total"],
        ["01.01", "Concreto", "m3", None, None],
        [None, "Concreto extra", "m3", None, 7],
    ]
    resultado, obs = leer_tabla(filas, "a.xlsx", "Hoja1", "X")
    assert any(o.nivel == "error" and "Fila sin código con cantidad 7.00; no se suma" in o.mensaje
               for o in obs)


def test_convertir_numero_no_finito():
    assert convertir_numero("1" + "0" * 400) == (None, None)
    assert convertir_numero(10 ** 400) == (None, None)
    assert convertir_numero(float("nan")) == (None, None)


def test_cantidad_fuera_de_rango():
    filas = [ENC, ["01.01", "Concreto", "m3", 9e307], ["01.02", "Acero", "kg", 5]]
    resultado, obs = leer_tabla(filas, "a.xlsx", "Hoja1", "X")
    assert [f.codigo for f in resultado] == ["01.02"]
    assert any(o.nivel == "error" and "Cantidad fuera de rango" in o.mensaje
               and o.codigo == "01.01" for o in obs)


def test_precio_fuera_de_rango():
    filas = [["Código", "Descripción", "Unidad", "Precio"], ["01.01", "x", "m3", 9e307]]
    precios, obs = leer_precios(_xlsx(filas, "precios.xlsx"))
    assert precios == {} and any("fuera de rango" in o.mensaje for o in obs)


def test_orden_codigo_digitos_unicode_no_revienta():
    assert orden_codigo("01.0²")[0] == float("inf")
    fila = FilaMetrado("E", "01.0²", "x", "m", 1.0, "a.xlsx", "H", 2)
    partidas, _ = consolidar([fila])
    assert len(partidas) == 1


def test_normalizar_texto_quita_control():
    assert normalizar_texto("a\x00b\x07c\td") == "abc d"
