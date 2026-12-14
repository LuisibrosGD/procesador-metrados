from procesador.lectura_tabla import especialidad_desde_nombre, leer_tabla

ENC = ["Ítem", "Descripción", "Und.", "Metrado"]


def leer(filas, esp="X"):
    return leer_tabla(filas, "a.xlsx", "Hoja1", esp)


def test_especialidad_desde_nombre():
    assert especialidad_desde_nombre("metrado_estructuras.xlsx") == "Estructuras"
    assert (
        especialidad_desde_nombre("metrado_instalaciones_sanitarias.pdf")
        == "Instalaciones Sanitarias"
    )
    assert especialidad_desde_nombre("") == "Sin especialidad"


def test_encabezado_debajo_de_titulos():
    filas = [
        ["Edificio Multifamiliar Demo"],
        ["Metrado general"],
        [],
        ENC,
        ["01.01", "Concreto", "m³", 10],
    ]
    filas_m, obs = leer(filas)
    assert len(filas_m) == 1
    assert filas_m[0].fila == 5
    assert filas_m[0].codigo == "01.01"
    assert filas_m[0].archivo == "a.xlsx" and filas_m[0].ubicacion == "Hoja1"


def test_especialidad_desde_celda():
    filas = [["Especialidad:", "Estructuras"], ENC, ["01.01", "Concreto", "m³", 10]]
    filas_m, _ = leer(filas, "X")
    assert filas_m[0].especialidad == "Estructuras"
    filas = [["Especialidad: Arquitectura"], ENC, ["01.01", "Muro", "m2", 5]]
    filas_m, _ = leer(filas, "X")
    assert filas_m[0].especialidad == "Arquitectura"


def test_titulos_no_se_suman():
    filas = [ENC, ["02", "CONCRETO ARMADO", None, None], ["02.01", "Zapatas", "m³", 3]]
    filas_m, obs = leer(filas)
    assert [f.codigo for f in filas_m] == ["02.01"]
    assert obs == []


def test_detalle_con_total():
    enc = ["Ítem", "Descripción", "Und", "Parcial", "Total"]
    filas = [enc, ["01", "Zapatas", "m³", None, 10.0], [None, "Eje A", None, 4.0, None],
             [None, "Eje B", None, 6.0, None]]
    filas_m, obs = leer(filas)
    assert filas_m[0].cantidad == 10.0
    assert obs == []
    filas[3][3] = 5.0
    filas_m, obs = leer(filas)
    assert filas_m[0].cantidad == 10.0
    assert len(obs) == 1 and "no coincide" in obs[0].mensaje
    assert obs[0].nivel == "advertencia"


def test_detalle_sin_total():
    filas = [ENC, ["01", "Zapatas", "m³", None], [None, "Eje A", None, 2.5],
             [None, "Eje B", None, 2.5]]
    filas_m, obs = leer(filas)
    assert filas_m[0].cantidad == 5.0
    assert obs == []


def test_detalle_huerfano():
    filas = [ENC, [None, "Eje A", None, 2.5], ["01", "Zapatas", "m³", 1]]
    filas_m, obs = leer(filas)
    assert len(filas_m) == 1
    assert len(obs) == 1
    assert obs[0].nivel == "error" and "Fila de detalle sin partida" in obs[0].mensaje
    assert obs[0].fila == 2


def test_cantidad_negativa_y_cero():
    filas = [ENC, ["01", "A", "m³", -3], ["02", "B", "m³", 0]]
    filas_m, obs = leer(filas)
    assert [f.codigo for f in filas_m] == ["02"]
    assert [(o.codigo, o.nivel) for o in obs] == [("01", "error"), ("02", "advertencia")]
    assert "negativa" in obs[0].mensaje and "cero" in obs[1].mensaje


def test_unidad_vacia_descarta_y_silencia_detalle():
    filas = [ENC, ["01", "A", None, 5], [None, "d1", None, 2.0], [None, "d2", None, 3.0]]
    filas_m, obs = leer(filas)
    assert filas_m == []
    assert len(obs) == 1 and obs[0].nivel == "error"
    assert "Unidad vacía o desconocida" in obs[0].mensaje


def test_formula_sin_valor():
    filas = [ENC, ["01", "A", "m³", None]]
    filas_m, obs = leer(filas)
    assert filas_m == []
    assert len(obs) == 1 and obs[0].nivel == "error"
    assert "Partida sin cantidad" in obs[0].mensaje


def test_info_unidad_y_texto():
    filas = [ENC, ["01", "A", "M3", "1,250.50"]]
    filas_m, obs = leer(filas)
    assert filas_m[0].cantidad == 1250.5
    assert filas_m[0].unidad == "m³"
    assert len(obs) == 2 and all(o.nivel == "info" for o in obs)


def test_unidad_ya_normalizada_es_silenciosa():
    filas_m, obs = leer([ENC, ["01", "A", "m³", 2]])
    assert obs == []


def test_encabezado_repetido_se_omite():
    filas = [ENC, ["01", "A", "m³", 2], ENC, ["02", "B", "m³", 3]]
    filas_m, obs = leer(filas)
    assert [f.codigo for f in filas_m] == ["01", "02"]
    assert obs == []


def test_partida_como_codigo_si_no_hay_otro():
    filas = [["Partida", "Descripción", "Unidad", "Cantidad"], ["01.01", "A", "kg", 4]]
    filas_m, _ = leer(filas)
    assert filas_m[0].codigo == "01.01" and filas_m[0].descripcion == "A"


def test_sin_encabezado():
    filas_m, obs = leer([["hola", "mundo"], [1, 2]])
    assert filas_m == []
    assert len(obs) == 1 and obs[0].nivel == "error" and obs[0].fila is None
    assert "Hoja sin encabezado reconocible" in obs[0].mensaje


def test_mensaje_con_formato_fijo():
    enc = ["Ítem", "Descripción", "Und", "Parcial", "Total"]
    filas = [enc, ["01", "A", "m³", None, 125430.55], [None, "d", None, 125430.00, None]]
    _, obs = leer(filas)
    assert obs[0].mensaje == (
        "El total (125,430.55) no coincide con la suma de parciales (125,430.00); "
        "se usa el total"
    )


def test_cantidad_no_numerica_en_partida():
    filas = [ENC, ["01", "A", "m³", "12 m3"], ["02", "B", "m³", "n/a"],
             [None, "d", None, 4.0]]
    filas_m, obs = leer(filas)
    assert [f.codigo for f in filas_m] == ["02"] and filas_m[0].cantidad == 4.0
    msgs = [(o.codigo, o.nivel, o.mensaje) for o in obs]
    assert ("01", "advertencia", "Cantidad no numérica: '12 m3'") in msgs
    assert ("01", "error", "Partida sin cantidad") in msgs
    assert ("02", "advertencia", "Cantidad no numérica: 'n/a'") in msgs


def test_cantidad_no_numerica_en_detalle():
    filas = [ENC, ["01", "A", "m³", None], [None, "d1", None, 2.0],
             [None, "d2", None, "abc"], [None, "solo texto", None, None]]
    filas_m, obs = leer(filas)
    assert filas_m[0].cantidad == 2.0
    assert [(o.fila, o.nivel, o.mensaje) for o in obs] == [
        (4, "advertencia", "Cantidad no numérica: 'abc'")]
