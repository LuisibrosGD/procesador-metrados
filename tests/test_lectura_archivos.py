from io import BytesIO

import openpyxl
from fpdf import FPDF

from procesador.lectura_excel import leer_excel
from procesador.lectura_pdf import leer_pdf
from procesador.modelos import ArchivoEntrada

ENCABEZADO = ["Item", "Descripcion", "Und", "Metrado"]


def _xlsx(hojas: dict[str, list[list]]) -> bytes:
    libro = openpyxl.Workbook()
    libro.remove(libro.active)
    for nombre, filas in hojas.items():
        hoja = libro.create_sheet(nombre)
        for fila in filas:
            hoja.append(fila)
    salida = BytesIO()
    libro.save(salida)
    return salida.getvalue()


def _pdf(paginas: list[list[list[str]]], texto_pagina1: str | None = None) -> bytes:
    pdf = FPDF()
    for n, filas in enumerate(paginas):
        pdf.add_page()
        pdf.set_font("Helvetica", size=10)
        if n == 0 and texto_pagina1:
            pdf.cell(0, 8, texto_pagina1, new_x="LMARGIN", new_y="NEXT")
        for fila in filas:
            for texto in fila:
                pdf.cell(40, 8, texto, border=1)
            pdf.ln(8)
    return bytes(pdf.output())


def test_excel_dos_hojas():
    contenido = _xlsx({
        "A": [ENCABEZADO, ["01.01", "Excavacion", "m3", 10]],
        "B": [ENCABEZADO, ["02.01", "Tarrajeo", "m2", 20]],
    })
    filas, obs = leer_excel(ArchivoEntrada("metrado_estructuras.xlsx", contenido))
    assert [(f.codigo, f.ubicacion) for f in filas] == [
        ("01.01", "Hoja A"), ("02.01", "Hoja B")]
    assert [o for o in obs if o.nivel != "info"] == []


def test_excel_hoja_invalida_no_detiene():
    contenido = _xlsx({
        "Notas": [["nada", "util"]],
        "Datos": [ENCABEZADO, ["01.01", "Excavacion", "m3", 10]],
    })
    filas, obs = leer_excel(ArchivoEntrada("metrado_estructuras.xlsx", contenido))
    assert len(filas) == 1 and filas[0].ubicacion == "Hoja Datos"
    errores = [o for o in obs if o.nivel == "error"]
    assert len(errores) == 1 and errores[0].ubicacion == "Hoja Notas"


def test_excel_formula_sin_valor_guardado():
    contenido = _xlsx({"Datos": [ENCABEZADO, ["01.01", "Excavacion", "m3", "=5*2"]]})
    filas, obs = leer_excel(ArchivoEntrada("metrado_estructuras.xlsx", contenido))
    assert filas == []
    assert any("sin cantidad" in o.mensaje.lower() for o in obs)


def test_pdf_tabla_en_dos_paginas():
    pagina1 = [ENCABEZADO, ["01.01", "Excavacion", "m3", "10.00"]]
    pagina2 = [ENCABEZADO, ["01.02", "Relleno", "m3", "5.50"]]
    contenido = _pdf([pagina1, pagina2], "Especialidad: Instalaciones Sanitarias")
    filas, obs = leer_pdf(ArchivoEntrada("metrado_sanitarias.pdf", contenido))
    assert [f.codigo for f in filas] == ["01.01", "01.02"]
    assert {f.especialidad for f in filas} == {"Instalaciones Sanitarias"}
    assert all(f.ubicacion == "PDF" for f in filas)
    assert [o for o in obs if o.nivel != "info"] == []


def test_pdf_sin_texto():
    pdf = FPDF()
    pdf.add_page()
    filas, obs = leer_pdf(ArchivoEntrada("metrado_vacio.pdf", bytes(pdf.output())))
    assert filas == []
    assert len(obs) == 1 and obs[0].nivel == "error"
    assert "PDF sin texto" in obs[0].mensaje
