from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from api.main import crear_app
from api.semilla import NOMBRE_BORRADOR_EJEMPLO
from procesador.pipeline import archivos_ejemplo

XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@pytest.fixture
def cliente():
    with TestClient(crear_app("sqlite://")) as c:
        yield c


def _crear(cliente, nombre="Borrador de prueba"):
    r = cliente.post("/borradores", json={"nombre": nombre})
    assert r.status_code == 200, r.text
    return r.json()["id"]


def _ejemplo(cliente):
    return next(b for b in cliente.get("/borradores").json() if b["es_ejemplo"])


VIGA = {"codigo": "03.01", "elemento": "Viga V-1", "veces": 2,
        "largo": 4.0, "ancho": 0.25, "alto": 0.5}


def test_catalogo(cliente):
    catalogo = cliente.get("/catalogo").json()
    assert len(catalogo) == 53
    assert all(p["especialidad"] for p in catalogo)
    assert set(catalogo[0]) == {"codigo", "descripcion", "unidad", "precio_unitario", "especialidad"}


def test_semilla_borrador(cliente):
    ejemplos = [b for b in cliente.get("/borradores").json() if b["es_ejemplo"]]
    assert len(ejemplos) == 1
    assert ejemplos[0]["nombre"] == NOMBRE_BORRADOR_EJEMPLO and ejemplos[0]["n_filas"] >= 6
    filas = cliente.get(f"/borradores/{ejemplos[0]['id']}").json()["filas"]
    assert {f["unidad"] for f in filas} >= {"m", "m²", "m³", "kg", "und"}
    assert all(f["parcial"] > 0 for f in filas)


def test_semilla_no_cambia_las_versiones(cliente):
    assert len(cliente.get("/versiones").json()) == 2


def test_flujo_completo(cliente):
    bid = _crear(cliente)
    f1 = cliente.post(f"/borradores/{bid}/filas", json=VIGA).json()
    f2 = cliente.post(f"/borradores/{bid}/filas",
                      json={"codigo": "03.02", "elemento": "Acero V-1", "cantidad": 120}).json()
    f3 = cliente.post(f"/borradores/{bid}/filas",
                      json={"codigo": "08.01", "elemento": "Puertas", "cantidad": 3}).json()
    assert f1["parcial"] == pytest.approx(1.0)
    r = cliente.put(f"/borradores/{bid}/filas/{f2['id']}",
                    json={"codigo": "03.02", "elemento": "Acero V-1", "cantidad": 150})
    assert r.status_code == 200 and r.json()["parcial"] == 150
    assert cliente.delete(f"/borradores/{bid}/filas/{f3['id']}").status_code == 204

    b = cliente.get(f"/borradores/{bid}").json()
    assert [f["id"] for f in b["filas"]] == [f1["id"], f2["id"]]
    assert set(b["filas"][0]) >= {"id", "codigo", "descripcion", "unidad", "especialidad",
                                  "elemento", "veces", "largo", "ancho", "alto", "cantidad",
                                  "parcial"}
    assert b["filas"][1]["parcial"] == 150 and b["filas"][1]["especialidad"] == "Estructuras"

    r = cliente.post(f"/borradores/{bid}/procesar", data={"nombre": "Registro v1"})
    assert r.status_code == 200, r.text
    cuerpo = r.json()
    assert cuerpo["n_partidas"] >= 1
    assert "Registro: Borrador de prueba" in cuerpo["archivos"]
    assert any(v["id"] == cuerpo["id"] for v in cliente.get("/versiones").json())


@pytest.mark.parametrize("cuerpo", [
    {"codigo": "03.01", "elemento": "x", "largo": 4, "ancho": 1},           # falta alto
    {"codigo": "05.01", "elemento": "x", "largo": 4, "ancho": 1, "alto": 2},  # sobra alto
    {"codigo": "03.02", "elemento": "x", "largo": 4},                       # kg con largo
    {"codigo": "06.04", "elemento": "x", "largo": 0},                       # medida 0
    {"codigo": "06.04", "elemento": "x", "largo": -2},                      # negativa
    {"codigo": "06.04", "elemento": "x", "largo": 1e12},                    # sobre el máximo
    {"codigo": "06.04", "elemento": "   ", "largo": 2},                     # elemento vacío
])
def test_medidas_invalidas(cliente, cuerpo):
    bid = _crear(cliente)
    r = cliente.post(f"/borradores/{bid}/filas", json=cuerpo)
    assert r.status_code == 400 and r.json()["detalle"]
    assert cliente.get(f"/borradores/{bid}").json()["filas"] == []


def test_editar_con_medidas_invalidas_no_cambia(cliente):
    bid = _crear(cliente)
    fid = cliente.post(f"/borradores/{bid}/filas", json=VIGA).json()["id"]
    r = cliente.put(f"/borradores/{bid}/filas/{fid}", json={**VIGA, "alto": None})
    assert r.status_code == 400 and "alto" in r.json()["detalle"]
    assert cliente.get(f"/borradores/{bid}").json()["filas"][0]["alto"] == 0.5


def test_codigo_desconocido(cliente):
    bid = _crear(cliente)
    r = cliente.post(f"/borradores/{bid}/filas",
                     json={"codigo": "99.99", "elemento": "x", "largo": 1})
    assert r.status_code == 400 and "99.99" in r.json()["detalle"]
    assert "no está en el catálogo" in r.json()["detalle"]


def test_codigo_con_espacios_se_sanea(cliente):
    bid = _crear(cliente)
    r = cliente.post(f"/borradores/{bid}/filas",
                     json={"codigo": " 06.04 ", "elemento": "  Derrames   ventana ", "largo": 2})
    assert r.status_code == 200
    fila = cliente.get(f"/borradores/{bid}").json()["filas"][0]
    assert fila["codigo"] == "06.04" and fila["elemento"] == "Derrames ventana"


def test_procesar_borrador_vacio(cliente):
    bid = _crear(cliente)
    r = cliente.post(f"/borradores/{bid}/procesar", data={"nombre": "Vacío"})
    assert r.status_code == 400 and r.json()["detalle"] == "El borrador no tiene filas"
    assert len(cliente.get("/versiones").json()) == 2


def test_procesar_mezclado(cliente):
    bid = _crear(cliente)
    cliente.post(f"/borradores/{bid}/filas", json=VIGA)
    archivo = archivos_ejemplo("A")[0]
    r = cliente.post(f"/borradores/{bid}/procesar", data={"nombre": "Mezcla"},
                     files=[("archivos", (archivo.nombre, archivo.contenido, XLSX))])
    assert r.status_code == 200, r.text
    assert set(r.json()["archivos"]) == {archivo.nombre, "Registro: Borrador de prueba"}


def test_procesar_vacio_con_archivo_es_valido(cliente):
    bid = _crear(cliente)
    archivo = archivos_ejemplo("A")[0]
    r = cliente.post(f"/borradores/{bid}/procesar", data={"nombre": "Solo archivo"},
                     files=[("archivos", (archivo.nombre, archivo.contenido, XLSX))])
    assert r.status_code == 200


def test_procesar_con_comparacion(cliente):
    bid = _ejemplo(cliente)["id"]
    previo = cliente.get("/versiones").json()[0]["id"]
    r = cliente.post(f"/borradores/{bid}/procesar",
                     data={"nombre": "Con comparación", "comparar_con": str(previo)})
    assert r.status_code == 200 and r.json()["comparacion"] is not None
    r = cliente.post(f"/borradores/{bid}/procesar",
                     data={"nombre": "Mala comparación", "comparar_con": "9999"})
    assert r.status_code == 404


def test_procesar_exige_nombre(cliente):
    bid = _ejemplo(cliente)["id"]
    r = cliente.post(f"/borradores/{bid}/procesar", data={"nombre": "  "})
    assert r.status_code == 400


def test_procesar_con_precios_propios_sin_el_codigo_da_observacion(cliente):
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.append(["Código", "Descripción", "Unidad", "Precio unitario"])
    ws.append(["03.01", "Concreto en vigas", "m3", 500])
    buf = BytesIO()
    wb.save(buf)
    bid = _crear(cliente)
    cliente.post(f"/borradores/{bid}/filas", json=VIGA)
    cliente.post(f"/borradores/{bid}/filas",
                 json={"codigo": "06.04", "elemento": "Derrames", "largo": 2})
    r = cliente.post(f"/borradores/{bid}/procesar", data={"nombre": "Precios propios"},
                     files=[("precios", ("precios.xlsx", buf.getvalue(), XLSX))])
    assert r.status_code == 200, r.text
    cuerpo = r.json()
    assert [p["codigo"] for p in cuerpo["partidas"]] == ["03.01"]
    assert any(o["codigo"] == "06.04" and o["nivel"] == "error" for o in cuerpo["observaciones"])


def test_exportar_excel(cliente):
    bid = _ejemplo(cliente)["id"]
    r = cliente.get(f"/borradores/{bid}/excel")
    assert r.status_code == 200 and r.headers["content-type"] == XLSX
    disposicion = r.headers["content-disposition"]
    assert disposicion.isascii() and disposicion.endswith('.xlsx"')
    assert load_workbook(BytesIO(r.content)).sheetnames


def test_no_borrar_ejemplo(cliente):
    bid = _ejemplo(cliente)["id"]
    r = cliente.delete(f"/borradores/{bid}")
    assert r.status_code == 400
    assert r.json()["detalle"] == "El borrador de ejemplo no se puede borrar"
    assert cliente.get(f"/borradores/{bid}").status_code == 200


def test_borrar_borrador(cliente):
    bid = _crear(cliente)
    cliente.post(f"/borradores/{bid}/filas", json=VIGA)
    assert cliente.delete(f"/borradores/{bid}").status_code == 204
    assert cliente.get(f"/borradores/{bid}").status_code == 404


def test_nombre_se_sanea(cliente):
    r = cliente.post("/borradores", json={"nombre": "  Mi   borrador  " + "x" * 200})
    assert r.status_code == 200 and len(r.json()["nombre"]) <= 120
    assert cliente.post("/borradores", json={"nombre": "   "}).status_code == 400


def test_limite_filas(cliente, monkeypatch):
    monkeypatch.setattr("api.registro.MAX_FILAS_BORRADOR", 3)
    bid = _crear(cliente)
    for _ in range(3):
        assert cliente.post(f"/borradores/{bid}/filas", json=VIGA).status_code == 200
    r = cliente.post(f"/borradores/{bid}/filas", json=VIGA)
    assert r.status_code == 400 and r.json()["detalle"] == "El borrador ya tiene 3 filas"
    assert len(cliente.get(f"/borradores/{bid}").json()["filas"]) == 3


def test_podar_borradores(cliente, monkeypatch):
    monkeypatch.setattr("api.db.MAX_BORRADORES", 2)
    ids = [_crear(cliente, f"Visitante {i}") for i in range(4)]
    borradores = cliente.get("/borradores").json()
    restantes = {b["id"] for b in borradores}
    assert restantes >= set(ids[-2:]) and not restantes & set(ids[:2])
    assert sum(b["es_ejemplo"] for b in borradores) == 1


def test_404(cliente):
    fila = {"codigo": "03.01", "elemento": "x", "largo": 1, "ancho": 1, "alto": 1}
    bid = _crear(cliente)
    assert cliente.get("/borradores/9999").status_code == 404
    assert cliente.post("/borradores/9999/filas", json=fila).status_code == 404
    assert cliente.put("/borradores/9999/filas/1", json=fila).status_code == 404
    assert cliente.put(f"/borradores/{bid}/filas/9999", json=fila).status_code == 404
    assert cliente.delete(f"/borradores/{bid}/filas/9999").status_code == 404
    assert cliente.delete("/borradores/9999").status_code == 404
    assert cliente.get("/borradores/9999/excel").status_code == 404
    assert cliente.post("/borradores/9999/procesar", data={"nombre": "x"}).status_code == 404


def test_fila_de_otro_borrador_da_404(cliente):
    a, b = _crear(cliente, "A"), _crear(cliente, "B")
    fid = cliente.post(f"/borradores/{a}/filas", json=VIGA).json()["id"]
    assert cliente.put(f"/borradores/{b}/filas/{fid}", json=VIGA).status_code == 404
    assert cliente.delete(f"/borradores/{b}/filas/{fid}").status_code == 404
    assert len(cliente.get(f"/borradores/{a}").json()["filas"]) == 1


def test_ejemplo_es_de_solo_lectura(cliente):
    ej = _ejemplo(cliente)["id"]
    fila_id = cliente.get(f"/borradores/{ej}").json()["filas"][0]["id"]
    esperado = "El borrador de ejemplo no se puede modificar; cree un borrador nuevo"
    respuestas = [
        cliente.post(f"/borradores/{ej}/filas", json=VIGA),
        cliente.put(f"/borradores/{ej}/filas/{fila_id}", json=VIGA),
        cliente.delete(f"/borradores/{ej}/filas/{fila_id}"),
    ]
    for r in respuestas:
        assert r.status_code == 400 and r.json()["detalle"] == esperado
    assert len(cliente.get(f"/borradores/{ej}").json()["filas"]) == 6
    assert cliente.get(f"/borradores/{ej}/excel").status_code == 200
    assert cliente.post(f"/borradores/{ej}/procesar", data={"nombre": "Ej"}).status_code == 200


def test_codigo_demasiado_largo(cliente):
    bid = _crear(cliente)
    r = cliente.post(f"/borradores/{bid}/filas",
                     json={"codigo": "9" * 21, "elemento": "x", "largo": 1})
    assert r.status_code == 400
    assert r.json()["detalle"] == "Código de partida demasiado largo"


def test_catalogo_en_cache_no_se_puede_mutar(cliente):
    from api.registro import _catalogo_ejemplo
    assert _catalogo_ejemplo() is _catalogo_ejemplo()
    assert isinstance(_catalogo_ejemplo(), tuple)


def _viga(largo, ancho=1.0, alto=1.0):
    return {"codigo": "03.01", "elemento": "Viga", "largo": largo, "ancho": ancho, "alto": alto}


def _n_filas(cliente, bid):
    return len(cliente.get(f"/borradores/{bid}").json()["filas"])


def test_fila_con_parcial_sobre_el_maximo_da_400(cliente):
    bid = _crear(cliente)
    r = cliente.post(f"/borradores/{bid}/filas",
                     json={**_viga(1e7), "veces": 1000, "ancho": 1e3, "alto": 1})
    assert r.status_code == 400
    assert "supera" in r.json()["detalle"]
    assert _n_filas(cliente, bid) == 0


def test_total_de_partida_sobre_el_maximo_da_400(cliente, monkeypatch):
    monkeypatch.setattr("procesador.registro.MAX_CANTIDAD", 100)
    monkeypatch.setattr("api.registro.MAX_CANTIDAD", 100)
    bid = _crear(cliente)
    assert cliente.post(f"/borradores/{bid}/filas", json=_viga(80)).status_code == 200
    r = cliente.post(f"/borradores/{bid}/filas", json=_viga(80))
    assert r.status_code == 400
    assert "El total de la partida 03.01 superaría" in r.json()["detalle"]
    assert _n_filas(cliente, bid) == 1
    fid = cliente.post(f"/borradores/{bid}/filas", json=_viga(10)).json()["id"]
    r = cliente.put(f"/borradores/{bid}/filas/{fid}", json=_viga(30))
    assert r.status_code == 400
    assert "El total de la partida 03.01 superaría" in r.json()["detalle"]
    assert cliente.put(f"/borradores/{bid}/filas/{fid}", json=_viga(15)).status_code == 200
    filas = cliente.get(f"/borradores/{bid}").json()["filas"]
    assert sorted(f["parcial"] for f in filas) == [15, 80]


def test_detalle_con_fila_vieja_invalida_no_da_500(cliente):
    from api import db
    from procesador.registro import FilaRegistro
    bid = _crear(cliente)
    with cliente.app.state.SessionLocal() as s:
        db.agregar_fila(s, bid, FilaRegistro("03.01", "Vieja", largo=1, ancho=1))  # falta alto
    r = cliente.get(f"/borradores/{bid}")
    assert r.status_code == 200
    assert r.json()["filas"][0]["parcial"] is None


@pytest.mark.parametrize("ruta", ["/borradores/99999999999", "/versiones/99999999999",
                                  "/borradores/99999999999/excel",
                                  "/versiones/99999999999/excel",
                                  "/comparar?anterior=99999999999&nueva=1"])
def test_ids_enormes_no_dan_500(cliente, ruta):
    r = cliente.get(ruta)
    assert r.status_code == 422  # se rechaza antes de llegar a la base (en Postgres daría 500)
    assert "inválidos" in r.json()["detalle"]


def test_id_de_fila_enorme_no_da_500(cliente):
    bid = _crear(cliente)
    assert cliente.delete(f"/borradores/{bid}/filas/99999999999").status_code == 422
