from datetime import datetime, timezone

from api.db import (cargar_resultado, crear_motor, guardar_resultado, listar_versiones,
                    normalizar_url, podar, sesion)
from api.semilla import sembrar
from procesador.modelos import Observacion, PartidaPresupuesto, Resultado


def _resultado(nombre="Entrega 1 – rev. A", dia=1):
    partidas = [
        PartidaPresupuesto("Estructuras", "01.01", "Concreto", "m3", 10.5, 300.0, 3150.0, 2),
        PartidaPresupuesto("Arquitectura", "02.01", "Muro", "m2", 4.0, None, 0.0, 1),
    ]
    obs = [
        Observacion("a.xlsx", "Hoja1", 7, "01.01", "advertencia", "Unidad distinta"),
        Observacion("b.pdf", "Página 1", None, None, "error", "No se pudo abrir"),
    ]
    return Resultado(nombre, datetime(2026, 12, dia, 10, 0, tzinfo=timezone.utc),
                     ["a.xlsx", "b.pdf"], partidas, obs)


def _sesion():
    return sesion(crear_motor("sqlite://"))


def test_guardar_y_cargar():
    r = _resultado()
    with _sesion()() as s:
        vid = guardar_resultado(s, r)
        cargado = cargar_resultado(s, vid)
    assert cargado.nombre == r.nombre
    assert cargado.archivos == r.archivos
    assert cargado.partidas == r.partidas
    assert cargado.observaciones == r.observaciones
    assert cargado.comparacion is None
    assert cargado.fecha.tzinfo is not None
    assert cargado.fecha.utcoffset() is not None


def test_cargar_inexistente():
    with _sesion()() as s:
        assert cargar_resultado(s, 99) is None


def test_listar_orden():
    with _sesion()() as s:
        a = guardar_resultado(s, _resultado("Primera", 1))
        b = guardar_resultado(s, _resultado("Segunda", 2), es_ejemplo=True)
        lista = listar_versiones(s)
    assert [v["id"] for v in lista] == [b, a]
    assert set(lista[0]) == {"id", "nombre", "fecha", "n_partidas", "costo_total", "es_ejemplo"}
    assert lista[0]["es_ejemplo"] is True
    assert lista[0]["n_partidas"] == 2
    assert lista[0]["costo_total"] == 3150.0
    assert isinstance(lista[0]["fecha"], str)


def test_podar():
    with _sesion()() as s:
        ejemplos = [guardar_resultado(s, _resultado(f"Ej {i}"), es_ejemplo=True) for i in range(3)]
        visitantes = [guardar_resultado(s, _resultado(f"V {i}")) for i in range(55)]
        assert podar(s) == 5
        ids = {v["id"] for v in listar_versiones(s)}
        assert set(ejemplos) <= ids
        assert set(visitantes[:5]).isdisjoint(ids)
        assert set(visitantes[5:]) <= ids
        assert len(ids) == 53
        assert podar(s) == 0


def test_podar_borra_hijos():
    from sqlalchemy import func, select

    from api.db import ObservacionDB, PartidaDB
    with _sesion()() as s:
        for i in range(3):
            guardar_resultado(s, _resultado(f"V {i}"))
        assert podar(s, maximo=1) == 2
        assert s.scalar(select(func.count()).select_from(PartidaDB)) == 2
        assert s.scalar(select(func.count()).select_from(ObservacionDB)) == 2


def test_sembrar_idempotente():
    with _sesion()() as s:
        sembrar(s)
        sembrar(s)
        lista = listar_versiones(s)
        assert len(lista) == 2
        assert all(v["es_ejemplo"] for v in lista)
        b = cargar_resultado(s, lista[0]["id"])
        a = cargar_resultado(s, lista[1]["id"])
    assert a.nombre == "Entrega 1 – planos rev. A"
    assert a.comparacion is None
    assert b.comparacion is not None
    assert b.comparacion.nombre_anterior == a.nombre


def test_normalizar_url():
    assert normalizar_url(None) == "sqlite:///historial.db"
    assert normalizar_url("") == "sqlite:///historial.db"
    assert normalizar_url("postgres://u:p@h/db") == "postgresql+psycopg://u:p@h/db"
    assert normalizar_url("postgresql://u:p@h/db") == "postgresql+psycopg://u:p@h/db"
    assert normalizar_url("postgresql+psycopg://u@h/db") == "postgresql+psycopg://u@h/db"
    assert normalizar_url("sqlite:///x.db") == "sqlite:///x.db"


def test_fecha_utc_se_guarda_y_carga_en_lima():
    from api.db import ZONA
    r = _resultado()
    with _sesion()() as s:
        cargado = cargar_resultado(s, guardar_resultado(s, r))
    assert cargado.fecha == r.fecha
    assert cargado.fecha.tzinfo == ZONA
