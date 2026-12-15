import pytest

from procesador.modelos import ArchivoEntrada
from procesador.pipeline import archivos_ejemplo, precios_ejemplo, procesar


def _procesar_A():
    return procesar(archivos_ejemplo("A"), precios_ejemplo(), "rev A")


def _mensajes(resultado, nivel):
    return [o.mensaje for o in resultado.observaciones if o.nivel == nivel]


def test_rev_A_punta_a_punta():
    r = _procesar_A()
    assert 40 <= r.n_partidas <= 60
    assert len({p.especialidad for p in r.partidas}) == 3
    assert any("negativa" in m for m in _mensajes(r, "error"))
    assert any("Unidad vacía" in m for m in _mensajes(r, "error"))
    assert any("sin precio" in m for m in _mensajes(r, "advertencia"))
    assert any("no coincide" in m for m in _mensajes(r, "advertencia"))
    assert r.costo_total == pytest.approx(sum(p.parcial for p in r.partidas))
    assert r.costo_total > 0
    por_codigo = {p.codigo: p for p in r.partidas}
    assert por_codigo["02.02"].cantidad == pytest.approx(4820.5)
    estructuras = [p for p in r.partidas if p.especialidad == "Estructuras"]
    assert not {"M3", "Kg."} & {p.unidad for p in estructuras}
    assert por_codigo["01.01"].unidad == "m³" and por_codigo["02.02"].unidad == "kg"
    assert [p.especialidad for p in r.partidas][0] == "Estructuras"


def test_rev_B_contra_A():
    a = _procesar_A()
    b = procesar(archivos_ejemplo("B"), precios_ejemplo(), "rev B",
                 anterior=(a.nombre, a.partidas))
    estados = {i.estado for i in b.comparacion.items}
    assert {"nueva", "eliminada", "aumentó", "disminuyó"} <= estados


def test_archivo_danado():
    validos = archivos_ejemplo("A")
    r = procesar([ArchivoEntrada("x.xlsx", b"no soy excel"), *validos],
                 precios_ejemplo(), "con dañado")
    assert sum("No se pudo abrir" in m for m in _mensajes(r, "error")) == 1
    assert r.n_partidas == _procesar_A().n_partidas


def test_extension_no_permitida():
    r = procesar([ArchivoEntrada("notas.docx", b"x"), *archivos_ejemplo("A")],
                 precios_ejemplo(), "con docx")
    assert any("Tipo de archivo no permitido" in m for m in _mensajes(r, "error"))
    assert r.n_partidas > 0


def test_extension_en_mayusculas():
    mayus = [ArchivoEntrada(a.nombre.upper(), a.contenido)
             for a in archivos_ejemplo("A")]
    r = procesar(mayus, precios_ejemplo(), "mayúsculas")
    assert r.n_partidas == _procesar_A().n_partidas


def test_resumen_de_la_app_no_se_suma():
    from procesador.salida_excel import escribir_excel

    b = procesar(archivos_ejemplo("B"), precios_ejemplo(), "rev B")
    resumen = ArchivoEntrada("resumen_rev-b.xlsx", escribir_excel(b))
    r = procesar([*archivos_ejemplo("B"), resumen], precios_ejemplo(), "con resumen")
    assert r.costo_total == pytest.approx(b.costo_total)
    assert {p.especialidad for p in r.partidas} == {p.especialidad for p in b.partidas}
    errores = [o for o in r.observaciones
               if o.nivel == "error" and o.archivo == "resumen_rev-b.xlsx"]
    assert len(errores) == 1
    assert "resumen generado por esta app" in errores[0].mensaje
