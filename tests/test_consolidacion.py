from procesador.consolidacion import consolidar
from procesador.modelos import FilaMetrado


def fila(codigo="01.1", cant=1.0, unidad="m3", desc="Concreto", esp="Estructuras", n=1):
    return FilaMetrado(esp, codigo, desc, unidad, cant, "a.xlsx", "Hoja1", n)


def test_suma_duplicados():
    partidas, obs = consolidar([fila(cant=2, n=1), fila(cant=3, n=2), fila(cant=5, n=3)])
    assert len(partidas) == 1
    assert partidas[0].cantidad == 10
    assert partidas[0].n_filas == 3
    assert type(partidas[0].cantidad) is float
    assert type(partidas[0].n_filas) is int
    assert obs == []


def test_unidades_distintas():
    partidas, obs = consolidar([fila(unidad="m3"), fila(unidad="m2", n=2)])
    assert len(partidas) == 2
    assert len(obs) == 1
    assert "unidades distintas" in obs[0].mensaje
    assert obs[0].nivel == "advertencia"
    assert obs[0].archivo == "(varios)"
    assert obs[0].fila is None


def test_descripciones_distintas():
    partidas, obs = consolidar([fila(desc="Concreto"), fila(desc="Hormigon", n=2)])
    assert len(partidas) == 1
    assert partidas[0].descripcion == "Concreto"
    assert len(obs) == 1
    assert "descripciones distintas" in obs[0].mensaje
    assert "'Concreto'" in obs[0].mensaje


def test_codigo_en_dos_especialidades():
    partidas, obs = consolidar([fila(esp="Estructuras"), fila(esp="Arquitectura", n=2)])
    assert len(partidas) == 2
    assert len(obs) == 1
    assert "Estructuras y Arquitectura" in obs[0].mensaje


def test_orden():
    partidas, _ = consolidar([fila("05.10"), fila("05.2", n=2), fila("01.1", n=3)])
    assert [p.codigo for p in partidas] == ["01.1", "05.2", "05.10"]


def test_orden_especialidades_por_codigo_menor():
    partidas, _ = consolidar([
        fila("09.1", esp="Arquitectura"), fila("05.1", esp="Arquitectura", n=2),
        fila("01.1", esp="Estructuras", n=3),
    ])
    assert [p.especialidad for p in partidas] == ["Estructuras", "Arquitectura", "Arquitectura"]
    assert [p.codigo for p in partidas] == ["01.1", "05.1", "09.1"]


def test_orden_especialidades_empate_por_aparicion():
    partidas, _ = consolidar([fila("01.1", esp="B"), fila("01.1", esp="A", n=2)])
    assert [p.especialidad for p in partidas] == ["B", "A"]


def test_vacio():
    assert consolidar([]) == ([], [])


def test_unidades_y_descripciones_distintas():
    partidas, obs = consolidar([
        fila(unidad="m3", desc="Concreto"), fila(unidad="m2", desc="Losa", n=2),
    ])
    assert [p.descripcion for p in partidas] == ["Concreto", "Concreto"]
    assert sum("descripciones distintas" in o.mensaje for o in obs) == 1
    assert sum("unidades distintas" in o.mensaje for o in obs) == 1
