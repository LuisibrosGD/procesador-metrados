from io import BytesIO

from openpyxl import Workbook

from procesador.modelos import ArchivoEntrada, PartidaConsolidada, Precio
from procesador.presupuesto import leer_precios, presupuestar


def _partida(codigo="01.01", unidad="m³", cantidad=45.0):
    return PartidaConsolidada("Estructuras", codigo, "Concreto", unidad, cantidad, 1)


def _excel(filas) -> ArchivoEntrada:
    wb = Workbook()
    ws = wb.active
    for f in filas:
        ws.append(f)
    buf = BytesIO()
    wb.save(buf)
    return ArchivoEntrada("precios.xlsx", buf.getvalue())


def test_parcial():
    pres, obs = presupuestar([_partida()], {"01.01": Precio("01.01", "Concreto", "m³", 420.0)})
    assert pres[0].parcial == 18900.0
    assert pres[0].precio_unitario == 420.0
    assert obs == []


def test_sin_precio():
    pres, obs = presupuestar([_partida()], {})
    assert pres[0].precio_unitario is None
    assert pres[0].parcial == 0.0
    assert obs[0].nivel == "advertencia"
    assert obs[0].mensaje == "Partida 01.01 sin precio unitario"


def test_unidad_distinta():
    pres, obs = presupuestar([_partida()], {"01.01": Precio("01.01", "Concreto", "m²", 420.0)})
    assert pres[0].precio_unitario == 420.0
    assert pres[0].parcial == 0.0
    assert obs[0].mensaje == "Unidad del metrado (m³) distinta a la del precio (m²)"


def test_leer_precios_con_titulo():
    archivo = _excel([
        ["Lista de precios - Edificio Multifamiliar Demo"],
        [],
        ["Código", "Descripción", "Und.", "Precio Unitario (S/)"],
        ["01.01", "Concreto", "m3", "1,250.00"],
        ["01.02", "Acero", "kg", 4.5],
    ])
    precios, obs = leer_precios(archivo)
    assert [o.nivel for o in obs] == ["info"]
    assert precios["01.01"].precio_unitario == 1250.0
    assert precios["01.01"].unidad == "m³"
    assert precios["01.02"].precio_unitario == 4.5


def test_precio_pu_como_encabezado():
    precios, _ = leer_precios(_excel([["Item", "Descripcion", "Unidad", "P.U."], ["1", "X", "m", 2]]))
    assert precios["1"].precio_unitario == 2.0


def test_precio_negativo_se_omite():
    archivo = _excel([
        ["Código", "Descripción", "Unidad", "Precio"],
        ["01.01", "Concreto", "m3", -5],
        ["01.02", "Acero", "kg", "abc"],
        ["01.03", "Ladrillo", "und", 1.2],
    ])
    precios, obs = leer_precios(archivo)
    assert list(precios) == ["01.03"]
    assert [o.nivel for o in obs] == ["error", "error"]
    assert [o.codigo for o in obs] == ["01.01", "01.02"]


def test_sin_encabezado():
    precios, obs = leer_precios(_excel([["a", "b"], [1, 2]]))
    assert precios == {}
    assert obs[0].mensaje == "Excel de precios sin encabezado reconocible"
    assert obs[0].nivel == "error"


def test_precio_texto_con_coma_decimal_avisa():
    precios, obs = leer_precios(_excel([
        ["Código", "Descripción", "Unidad", "Precio"],
        ["01.01", "Concreto", "m3", "12,50"],
    ]))
    assert precios["01.01"].precio_unitario == 12.5
    assert len(obs) == 1
    assert obs[0].nivel == "advertencia"
    assert "12.50" in obs[0].mensaje


def test_codigo_repetido_usa_el_ultimo():
    precios, obs = leer_precios(_excel([
        ["Código", "Descripción", "Unidad", "Precio"],
        ["01.01", "Concreto", "m3", 10],
        ["01.01", "Concreto", "m3", 20],
    ]))
    assert precios["01.01"].precio_unitario == 20.0
    assert [o.nivel for o in obs] == ["advertencia"]
    assert obs[0].mensaje == "Código 01.01 repetido en la lista de precios; se usa el último"
