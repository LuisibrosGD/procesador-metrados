from io import BytesIO

import openpyxl

from procesador.exportar_registro import exportar_borrador
from procesador.lectura_excel import leer_excel
from procesador.modelos import ArchivoEntrada
from procesador.registro import FilaRegistro, PartidaCatalogo, calcular_parcial

CATALOGO = [
    PartidaCatalogo("01.01", "Zanja", "m", 10.0, "Estructuras"),
    PartidaCatalogo("02.01", "Losa", "m²", 10.0, "Estructuras"),
    PartidaCatalogo("02.02", "Concreto", "m³", 10.0, "Estructuras"),
    PartidaCatalogo("05.01", "Acero", "kg", 10.0, "Arquitectura"),
    PartidaCatalogo("05.02", "Puerta", "und", 10.0, "Arquitectura"),
]
FILAS = [
    FilaRegistro("02.02", "Zapata Z-1", 2, 1.5, 1.5, 0.5),
    FilaRegistro("01.01", "Eje A", 1, 12.5),
    FilaRegistro("01.01", "=Eje B", 2, 3.25),
    FilaRegistro("02.01", "Losa N1", 1, 4, 5),
    FilaRegistro("05.01", "Viga V-1", 1, cantidad=120.5),
    FilaRegistro("05.02", "Puertas P1", 1, cantidad=8),
    FilaRegistro("99.99", "Desconocida", 1, cantidad=1),
    FilaRegistro("05.02", "Inválida", 1, largo=3),
]


def test_ida_y_vuelta():
    datos = exportar_borrador("Torre A", FILAS, CATALOGO)
    filas, obs = leer_excel(ArchivoEntrada("x.xlsx", datos))
    assert [o for o in obs if o.nivel in ("error", "advertencia")] == []
    esperado: dict[str, float] = {}
    unidades = {p.codigo: p.unidad for p in CATALOGO}
    for f in FILAS:
        if f.codigo in unidades:
            try:
                p = calcular_parcial(unidades[f.codigo], f)
            except ValueError:
                continue
            esperado[f.codigo] = esperado.get(f.codigo, 0) + p
    leido: dict[str, float] = {}
    for f in filas:
        leido[f.codigo] = leido.get(f.codigo, 0) + f.cantidad
    assert set(leido) == set(esperado) and len(esperado) == 5
    for codigo, valor in esperado.items():
        assert abs(leido[codigo] - valor) < 1e-9


def test_una_hoja_por_especialidad():
    wb = openpyxl.load_workbook(BytesIO(exportar_borrador("Torre A", FILAS, CATALOGO)))
    assert wb.sheetnames == ["Estructuras", "Arquitectura"]
    ws = wb["Estructuras"]
    assert ws["A1"].value == "Edificio Multifamiliar Demo"
    assert ws["A2"].value == "Metrado registrado: Torre A"
    assert ws["A3"].value == "Especialidad: Estructuras"
    assert [c.value for c in ws[5]] == [
        "Ítem", "Descripción", "Und.", "Elemento", "Veces", "Largo", "Ancho", "Alto",
        "Parcial", "Total"]


def test_sin_formulas():
    wb = openpyxl.load_workbook(BytesIO(exportar_borrador("=Torre", FILAS, CATALOGO)))
    celdas = [c for ws in wb.worksheets for fila in ws.iter_rows() for c in fila]
    assert all(c.data_type != "f" for c in celdas)
    assert any(c.value == "=Eje B" for c in celdas)
