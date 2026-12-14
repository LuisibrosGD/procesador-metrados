import pytest

from procesador.limpieza import (clave, convertir_numero, normalizar_texto,
                                 normalizar_unidad, orden_codigo)


@pytest.mark.parametrize("entrada,esperado", [
    ("M3", "m³"), ("m3", "m³"), ("M³", "m³"), ("mt3", "m³"),
    ("kg", "kg"), ("KG", "kg"), ("Kg.", "kg"),
    ("m2", "m²"), ("M2", "m²"), ("ml", "m"), ("m.l.", "m"), ("m", "m"),
    ("und", "und"), ("u", "und"), ("pza", "und"), ("glb", "glb"),
    ("pto", "pto"), ("PTO.", "pto"), ("pt", "pto"), ("punto", "pto"),
    ("", None), (None, None), ("xyz", None)])
def test_normalizar_unidad(entrada, esperado): assert normalizar_unidad(entrada) == esperado


@pytest.mark.parametrize("entrada,valor,nota", [
    (12.5, 12.5, None), (3, 3.0, None),
    ("1,250.50", 1250.5, "info"), (" 45 ", 45.0, "info"), ("1 250.5", 1250.5, "info"),
    ("1,250", 1250.0, "info"), ("12,5", 12.5, "advertencia"), ("12,50", 12.5, "advertencia"),
    ("abc", None, None), ("", None, None), (None, None, None)])
def test_convertir_numero(entrada, valor, nota): assert convertir_numero(entrada) == (valor, nota)


def test_clave(): assert clave("  Descripción ") == "descripcion" and clave("Und.") == "und" and clave("ÍTEM") == "item"
def test_normalizar_texto(): assert normalizar_texto("  Concreto   f'c=210 ") == "Concreto f'c=210"
def test_orden_codigo(): assert sorted(["02.10", "02.2", "01"], key=orden_codigo) == ["01", "02.2", "02.10"]
