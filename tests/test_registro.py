import pytest

from procesador.modelos import Precio
from procesador.pipeline import archivos_ejemplo, precios_ejemplo, procesar
from procesador.registro import (
    FilaRegistro,
    PartidaCatalogo,
    calcular_parcial,
    catalogo_desde_precios,
    especialidad_de_codigo,
    filas_desde_registro,
    medidas_requeridas,
)


def test_especialidad_de_codigo():
    assert especialidad_de_codigo("02.01") == "Estructuras"
    assert especialidad_de_codigo("05.10") == "Arquitectura"
    assert especialidad_de_codigo("13.03") == "Instalaciones"
    assert especialidad_de_codigo("20.01") == "Sin especialidad"
    assert especialidad_de_codigo("abc") == "Sin especialidad"


def test_medidas_requeridas():
    assert medidas_requeridas("m³") == ("largo", "ancho", "alto")
    assert medidas_requeridas("M3") == ("largo", "ancho", "alto")
    assert medidas_requeridas("m²") == ("largo", "ancho")
    assert medidas_requeridas("m") == ("largo",)
    assert medidas_requeridas("kg") == ("cantidad",)


def test_calcular_parcial_m3():
    fila = FilaRegistro("01.01", "Columnas", veces=12, largo=0.30, ancho=0.50, alto=2.80)
    assert calcular_parcial("m³", fila) == pytest.approx(5.04)


def test_calcular_parcial_m():
    assert calcular_parcial("m", FilaRegistro("x", "e", veces=3, largo=4.5)) == pytest.approx(13.5)


def test_calcular_parcial_m2():
    fila = FilaRegistro("x", "e", veces=2, largo=3, ancho=2.5)
    assert calcular_parcial("m²", fila) == pytest.approx(15.0)


def test_calcular_parcial_kg():
    assert calcular_parcial("kg", FilaRegistro("x", "e", veces=2, cantidad=150.5)) == pytest.approx(301.0)


def test_faltan_medidas():
    with pytest.raises(ValueError, match="largo, ancho y alto"):
        calcular_parcial("m³", FilaRegistro("x", "e", largo=1, ancho=1))


def test_sobran_medidas():
    with pytest.raises(ValueError, match="alto"):
        calcular_parcial("m²", FilaRegistro("x", "e", largo=1, ancho=1, alto=1))


@pytest.mark.parametrize("valor", [0, -1, 2e9, float("nan")])
def test_medida_fuera_de_rango(valor):
    with pytest.raises(ValueError):
        calcular_parcial("m", FilaRegistro("x", "e", largo=valor))


def test_veces_fuera_de_rango():
    with pytest.raises(ValueError):
        calcular_parcial("m", FilaRegistro("x", "e", veces=0, largo=1))


def test_catalogo_desde_precios_ordenado():
    precios = {
        "10.01": Precio("10.01", "Salida", "pto", 50.0),
        "02.01": Precio("02.01", "Concreto", "m3", 400.0),
        "01.01": Precio("01.01", "Zanja", "M3", 30.0),
    }
    catalogo = catalogo_desde_precios(precios)
    assert [p.codigo for p in catalogo] == ["01.01", "02.01", "10.01"]
    assert [p.especialidad for p in catalogo] == ["Estructuras", "Estructuras", "Instalaciones"]


def _catalogo():
    return [
        PartidaCatalogo("01.01", "Excavación", "m³", 30.0, "Estructuras"),
        PartidaCatalogo("02.02", "Acero", "kg", 5.0, "Estructuras"),
    ]


def test_filas_desde_registro():
    filas = [
        FilaRegistro("01.01", "Zapata Z-1", veces=4, largo=1, ancho=1, alto=0.5),
        FilaRegistro("02.02", "Estribos", cantidad=100),
        FilaRegistro("99.99", "Fantasma", cantidad=1),
        FilaRegistro("01.01", "Zapata mala", largo=1, ancho=1),
    ]
    validas, obs = filas_desde_registro("X", filas, _catalogo())
    assert len(validas) == 2
    assert all(f.archivo == "Registro: X" for f in validas)
    assert validas[0].cantidad == pytest.approx(2.0)
    assert validas[0].ubicacion == "Zapata Z-1" and validas[0].fila == 1
    assert validas[0].especialidad == "Estructuras" and validas[0].unidad == "m³"
    assert [o.nivel for o in obs] == ["error", "error"]
    assert "Partida 99.99 no está en el catálogo" in obs[0].mensaje
    assert "largo, ancho y alto" in obs[1].mensaje
    assert obs[1].fila == 4


def test_procesar_con_filas_extra():
    base = procesar(archivos_ejemplo("A"), precios_ejemplo(), "A")
    antes = {p.codigo: p.cantidad for p in base.partidas}
    extra = filas_desde_registro(
        "X", [FilaRegistro("02.02", "Refuerzo", veces=2, cantidad=50)], _catalogo())
    r = procesar(archivos_ejemplo("A"), precios_ejemplo(), "A",
                 filas_extra=extra, nombres_extra=["Registro: X"])
    despues = {p.codigo: p.cantidad for p in r.partidas}
    assert despues["02.02"] == pytest.approx(antes["02.02"] + 100)
    assert "Registro: X" in r.archivos
    assert base.archivos == r.archivos[:-1]


def test_procesar_solo_registro():
    extra = filas_desde_registro(
        "X", [FilaRegistro("02.02", "Refuerzo", cantidad=50)], _catalogo())
    r = procesar([], precios_ejemplo(), "X", filas_extra=extra, nombres_extra=["Registro: X"])
    assert [p.codigo for p in r.partidas] == ["02.02"]
    assert r.partidas[0].cantidad == pytest.approx(50)
    assert r.archivos == ["Registro: X"]


def test_parcial_no_supera_el_maximo():
    with pytest.raises(ValueError, match="El parcial resultante supera 1,000,000,000"):
        calcular_parcial("m", FilaRegistro("x", "e", veces=1000, largo=1e7))


def test_mensajes_nombran_la_unidad():
    with pytest.raises(ValueError, match="Para m³ se necesitan largo, ancho y alto"):
        calcular_parcial("m³", FilaRegistro("x", "e", largo=1, ancho=1))
    with pytest.raises(ValueError, match="Para m² no se usa alto"):
        calcular_parcial("m²", FilaRegistro("x", "e", largo=1, ancho=1, alto=1))
