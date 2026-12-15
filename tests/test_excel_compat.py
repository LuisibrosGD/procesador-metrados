import re
import zipfile
from io import BytesIO

from openpyxl import Workbook, load_workbook
from openpyxl.styles import PatternFill

from procesador.excel_compat import compatible_con_excel


def _libro() -> bytes:
    wb = Workbook()
    ws = wb.active
    ws["A1"] = "07.02"
    ws["B1"] = 1234.5
    ws["B1"].number_format = "#,##0.00"
    ws["A2"].fill = PatternFill("solid", fgColor="1F4E78")
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _xml(contenido: bytes, nombre: str) -> str:
    with zipfile.ZipFile(BytesIO(contenido)) as z:
        return z.read(nombre).decode()


def test_marca_los_estilos_como_aplicados():
    estilos = _xml(compatible_con_excel(_libro()), "xl/styles.xml")
    celdas = re.search(r"<cellXfs.*?</cellXfs>", estilos, re.S).group(0)
    xfs = re.findall(r"<xf [^>]*>", celdas)
    assert xfs and all('applyFill="1"' in x and 'applyNumberFormat="1"' in x for x in xfs)


def test_ignora_numero_guardado_como_texto():
    hoja = _xml(compatible_con_excel(_libro()), "xl/worksheets/sheet1.xml")
    assert '<ignoredError sqref="A1:B2" numberStoredAsText="1"/>' in hoja
    assert hoja.index("<ignoredErrors") > hoja.index("<pageMargins")


def test_el_libro_sigue_abriendo_igual():
    wb = load_workbook(BytesIO(compatible_con_excel(_libro())))
    ws = wb.active
    assert ws["A1"].value == "07.02" and ws["B1"].number_format == "#,##0.00"
    assert ws["A2"].fill.fgColor.rgb.endswith("1F4E78")


def test_aplicarlo_dos_veces_no_duplica():
    una = compatible_con_excel(_libro())
    dos = compatible_con_excel(una)
    assert _xml(dos, "xl/worksheets/sheet1.xml").count("<ignoredErrors") == 1
    assert _xml(dos, "xl/styles.xml").count('applyFill="1"') == _xml(una, "xl/styles.xml").count('applyFill="1"')
