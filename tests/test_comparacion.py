from procesador.comparacion import comparar
from procesador.modelos import PartidaPresupuesto


def _p(codigo, cantidad, precio, esp="Estructuras", unidad="m3", desc=None):
    return PartidaPresupuesto(
        especialidad=esp, codigo=codigo, descripcion=desc or f"Partida {codigo}",
        unidad=unidad, cantidad=cantidad, precio_unitario=precio,
        parcial=cantidad * precio, n_filas=1,
    )


def test_cinco_estados():
    anteriores = [
        _p("01.01", 10, 100),   # aumenta a 15 -> +500
        _p("01.02", 20, 50),    # disminuye a 10 -> -500
        _p("01.03", 5, 10),     # sin cambio
        _p("01.04", 4, 25),     # eliminada -> -100
    ]
    nuevas = [
        _p("01.01", 15, 100),
        _p("01.02", 10, 50),
        _p("01.03", 5, 10),
        _p("01.05", 3, 40),     # nueva -> +120
    ]
    comp = comparar(anteriores, nuevas, "v1")
    por_codigo = {i.codigo: i for i in comp.items}
    assert {c: i.estado for c, i in por_codigo.items()} == {
        "01.01": "aumentó", "01.02": "disminuyó", "01.03": "sin cambio",
        "01.04": "eliminada", "01.05": "nueva",
    }
    assert por_codigo["01.01"].diferencia == 5
    assert por_codigo["01.01"].diferencia_soles == 500
    assert por_codigo["01.01"].porcentaje == 50.0
    assert por_codigo["01.02"].diferencia_soles == -500
    assert por_codigo["01.04"].cantidad_nueva == 0
    assert por_codigo["01.04"].parcial_nuevo == 0
    assert por_codigo["01.04"].diferencia_soles == -100
    assert por_codigo["01.04"].porcentaje == -100.0
    assert por_codigo["01.05"].cantidad_anterior == 0
    assert por_codigo["01.05"].diferencia_soles == 120
    assert por_codigo["01.05"].porcentaje is None
    # orden por |dif soles| desc; empate 500/-500 se resuelve por código
    assert [i.codigo for i in comp.items] == ["01.01", "01.02", "01.05", "01.04", "01.03"]
    assert comp.nombre_anterior == "v1"


def test_cambio_de_precio_sin_cambio_de_cantidad():
    comp = comparar([_p("01.01", 10, 100)], [_p("01.01", 10, 120)], "v1")
    item = comp.items[0]
    assert item.estado == "sin cambio"
    assert item.diferencia_soles == 200
    assert item.porcentaje == 0.0


def test_porcentaje_item_sobre_cantidad():
    comp = comparar([_p("01.01", 10, 100)], [_p("01.01", 12, 100)], "v1")
    assert comp.items[0].porcentaje == 20.0


def test_totales():
    comp = comparar([_p("01.01", 10, 100)], [_p("01.01", 11, 100)], "v1")
    assert comp.total_anterior == 1000
    assert comp.total_nuevo == 1100
    assert comp.diferencia_soles == 100
    assert comp.porcentaje == 10.0


def test_anterior_vacio():
    comp = comparar([], [_p("01.01", 10, 100), _p("01.02", 2, 50)], "v0")
    assert {i.estado for i in comp.items} == {"nueva"}
    assert comp.total_anterior == 0
    assert comp.porcentaje is None
    assert all(i.porcentaje is None for i in comp.items)


def test_ambos_vacios_y_tipos_python():
    comp = comparar([], [], "v0")
    assert comp.items == [] and comp.porcentaje is None
    comp = comparar([_p("01.01", 1, 10)], [_p("01.01", 2, 10)], "v1")
    i = comp.items[0]
    for valor in (i.cantidad_anterior, i.cantidad_nueva, i.parcial_nuevo, i.diferencia_soles, comp.total_nuevo):
        assert type(valor) is float
