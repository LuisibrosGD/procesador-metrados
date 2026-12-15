import re
from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from openpyxl import Workbook

from api.main import crear_app
from api.semilla import NOMBRE_A
from procesador.pipeline import archivos_ejemplo

XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@pytest.fixture
def cliente():
    with TestClient(crear_app("sqlite://")) as c:
        yield c


def _subir(archivos):
    return [("archivos", (a.nombre, a.contenido, XLSX)) for a in archivos]


def _xlsx_vacio():
    wb = Workbook()
    wb.active.append(["esto", "no es", "una tabla de metrados"])
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_salud(cliente):
    r = cliente.get("/salud")
    assert r.status_code == 200 and r.json() == {"estado": "ok"}


def test_versiones_semilla(cliente):
    versiones = cliente.get("/versiones").json()
    assert len(versiones) == 2
    assert all(v["es_ejemplo"] for v in versiones)


def test_procesar_ejemplo(cliente):
    r = cliente.post("/procesar-ejemplo")
    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["id"] > 0 and cuerpo["n_partidas"] > 0
    assert cuerpo["comparacion"]["nombre_anterior"] == NOMBRE_A
    assert len(cliente.get("/versiones").json()) == 3


def test_procesar_subiendo_archivos(cliente):
    id_a = next(v["id"] for v in cliente.get("/versiones").json() if v["nombre"] == NOMBRE_A)
    r = cliente.post("/procesar", files=_subir(archivos_ejemplo("B")),
                     data={"nombre": "Mi entrega – rev. B", "comparar_con": str(id_a)})
    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["comparacion"] is not None
    assert set(cuerpo) == {"id", "nombre", "fecha", "archivos", "costo_total", "n_partidas",
                           "costo_por_especialidad", "partidas", "observaciones", "comparacion"}
    detalle = cliente.get(f"/versiones/{cuerpo['id']}").json()
    assert detalle["n_partidas"] == cuerpo["n_partidas"]
    assert detalle["comparacion"]["nombre_anterior"] == NOMBRE_A


def test_descargar_excel(cliente):
    nuevo = cliente.post("/procesar-ejemplo", data={"nombre": "Entrega 2 – rev. B ñandú"}).json()
    r = cliente.get(f"/versiones/{nuevo['id']}/excel")
    assert r.status_code == 200
    assert r.headers["content-type"] == XLSX
    disposicion = r.headers["content-disposition"]
    nombre = re.search(r'filename="([^"]+)"', disposicion).group(1)
    assert nombre.isascii() and nombre.endswith(".xlsx")
    assert r.content[:2] == b"PK"


def test_comparar_json_y_xlsx(cliente):
    a, b = sorted(v["id"] for v in cliente.get("/versiones").json())
    j = cliente.get("/comparar", params={"anterior": a, "nueva": b})
    assert j.status_code == 200
    assert j.json()["nombre_anterior"] == NOMBRE_A and j.json()["items"]
    x = cliente.get("/comparar", params={"anterior": a, "nueva": b, "formato": "xlsx"})
    assert x.status_code == 200 and x.headers["content-type"] == XLSX
    assert x.headers["content-disposition"].isascii()


def test_errores(cliente):
    antes = len(cliente.get("/versiones").json())
    ok = ("archivos", ("a.xlsx", _xlsx_vacio(), XLSX))

    grande = cliente.post("/procesar", data={"nombre": "x"},
                          files=[("archivos", ("grande.xlsx", b"0" * (6 * 1024 * 1024), XLSX))])
    assert grande.status_code == 413 and "supera 5 MB" in grande.json()["detalle"]

    docx = cliente.post("/procesar", data={"nombre": "x"},
                        files=[("archivos", ("a.docx", b"x", "application/msword"))])
    assert docx.status_code == 400 and set(docx.json()) == {"detalle"}

    once = cliente.post("/procesar", data={"nombre": "x"}, files=[ok] * 11)
    assert once.status_code == 400
    assert cliente.post("/procesar", data={"nombre": "x"}).status_code == 400
    assert cliente.post("/procesar", data={"nombre": "  "}, files=[ok]).status_code == 400
    assert cliente.post("/procesar", data={"nombre": "x"}, files=[ok, (
        "precios", ("p.pdf", b"x", "application/pdf"))]).status_code == 400

    no_existe = cliente.post("/procesar", data={"nombre": "x", "comparar_con": "999"}, files=[ok])
    assert no_existe.status_code == 404
    assert no_existe.json() == {"detalle": "No existe la versión 999"}
    assert cliente.get("/versiones/999").status_code == 404
    assert cliente.get("/versiones/999/excel").status_code == 404

    invalido = cliente.get("/versiones/abc")
    assert invalido.status_code == 422
    assert invalido.json()["detalle"].startswith("Datos de entrada inválidos")
    assert len(cliente.get("/versiones").json()) == antes


def test_extension_en_mayusculas(cliente):
    r = cliente.post("/procesar", data={"nombre": "x"},
                     files=[("archivos", ("A.XLSX", _xlsx_vacio(), XLSX))])
    assert r.status_code == 200


def test_sin_hojas_reconocibles(cliente):
    r = cliente.post("/procesar", data={"nombre": "Vacío"},
                     files=[("archivos", ("vacio.xlsx", _xlsx_vacio(), XLSX))])
    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["n_partidas"] == 0 and cuerpo["observaciones"]
    assert cliente.get(f"/versiones/{cuerpo['id']}/excel").status_code == 200


def test_nombre_con_caracteres_de_control(cliente):
    r = cliente.post("/procesar", data={"nombre": "a\x07b\x00c"},
                     files=[("archivos", ("vacio.xlsx", _xlsx_vacio(), XLSX))])
    assert r.status_code == 200
    assert r.json()["nombre"] == "abc"
    assert cliente.get(f"/versiones/{r.json()['id']}/excel").status_code == 200


def test_nombre_largo_se_recorta_y_solo_control_es_vacio(cliente):
    r = cliente.post("/procesar", data={"nombre": "x" * 500},
                     files=[("archivos", ("vacio.xlsx", _xlsx_vacio(), XLSX))])
    assert len(r.json()["nombre"]) == 120
    r = cliente.post("/procesar", data={"nombre": "\x00\x07"},
                     files=[("archivos", ("vacio.xlsx", _xlsx_vacio(), XLSX))])
    assert r.status_code == 400


def test_nombre_de_archivo_con_control(cliente):
    r = cliente.post("/procesar", data={"nombre": "x"},
                     files=[("archivos", ("va\x07cio.xlsx", _xlsx_vacio(), XLSX))])
    assert r.status_code == 200
    assert "\x07" not in "".join(r.json()["archivos"])


def test_error_interno_responde_json(monkeypatch):
    app = crear_app("sqlite://")

    @app.get("/boom")
    def boom():
        raise RuntimeError("fallo")

    with TestClient(app, raise_server_exceptions=False) as c:
        r = c.get("/boom")
    assert r.status_code == 500
    assert r.json() == {"detalle": "Error interno al procesar la solicitud"}


def test_limite_de_bytes_se_lee_acotado(cliente, monkeypatch):
    monkeypatch.setattr("api.main.MAX_BYTES", 100)
    r = cliente.post("/procesar", data={"nombre": "x"},
                     files=[("archivos", ("a.xlsx", _xlsx_vacio(), XLSX))])
    assert r.status_code == 413
    r = cliente.post("/procesar", data={"nombre": "x"},
                     files=[("archivos", ("a.xlsx", b"x" * 10, XLSX))],
                     )
    assert r.status_code == 200  # 10 bytes caben; el contenido inválido se reporta como observación
    r = cliente.post("/procesar", data={"nombre": "x"},
                     files=[("archivos", ("a.xlsx", b"x" * 10, XLSX)),
                            ("precios", ("p.xlsx", _xlsx_vacio(), XLSX))])
    assert r.status_code == 413


def test_errores_de_multipart_en_espanol(monkeypatch):
    from starlette.exceptions import HTTPException as HTTPStarlette
    app = crear_app("sqlite://")

    @app.get("/multipart")
    def falso():
        raise HTTPStarlette(400, "Part exceeded maximum size of 1024KB.")

    with TestClient(app) as c:
        r = c.get("/multipart")
    assert r.status_code == 400
    assert r.json()["detalle"] == "Archivo o formulario demasiado grande"


ORIGEN = "https://demo.example"


@pytest.fixture
def cliente_cors(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", f"{ORIGEN}, https://otra-web.example")
    with TestClient(crear_app("sqlite://")) as c:
        yield c


def test_cors_origen_permitido(cliente_cors):
    for origen in (ORIGEN, "https://otra-web.example"):
        r = cliente_cors.get("/salud", headers={"Origin": origen})
        assert r.headers["access-control-allow-origin"] == origen


def test_cors_origen_no_permitido(cliente_cors):
    r = cliente_cors.get("/salud", headers={"Origin": "https://otro.example"})
    assert r.status_code == 200
    assert "access-control-allow-origin" not in r.headers


def test_cors_expone_content_disposition(cliente_cors):
    preflight = cliente_cors.options("/versiones/1/excel", headers={
        "Origin": ORIGEN, "Access-Control-Request-Method": "GET"})
    assert preflight.status_code == 200
    r = cliente_cors.get("/versiones/1/excel", headers={"Origin": ORIGEN})
    assert r.status_code == 200
    assert "Content-Disposition" in r.headers["access-control-expose-headers"]


def test_cors_por_defecto_localhost(monkeypatch):
    monkeypatch.delenv("CORS_ORIGINS", raising=False)
    with TestClient(crear_app("sqlite://")) as c:
        r = c.get("/salud", headers={"Origin": "http://localhost:5173"})
    assert r.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_cors_en_error_interno(cliente_cors, monkeypatch):
    """Sin la cabecera, el navegador oculta el mensaje y parece un fallo de conexión."""
    def _falla(*_):
        raise RuntimeError("fallo")
    monkeypatch.setattr("api.main.listar_versiones", _falla)
    r = cliente_cors.get("/versiones", headers={"Origin": ORIGEN})
    assert r.status_code == 500
    assert r.json() == {"detalle": "Error interno al procesar la solicitud"}
    assert r.headers["access-control-allow-origin"] == ORIGEN


def _origen_permitido(monkeypatch, variable, origen):
    monkeypatch.setenv("CORS_ORIGINS", variable)
    with TestClient(crear_app("sqlite://")) as c:
        return c.get("/salud", headers={"Origin": origen}).headers.get("access-control-allow-origin")


def test_cors_tolera_barra_final(monkeypatch):
    assert _origen_permitido(monkeypatch, f"{ORIGEN}/", ORIGEN) == ORIGEN


@pytest.mark.parametrize("variable", ["", "  ", " , "])
def test_cors_valor_vacio_usa_localhost(monkeypatch, variable):
    local = "http://localhost:5173"
    assert _origen_permitido(monkeypatch, variable, local) == local


def test_borrar_version(cliente):
    id_a = next(v["id"] for v in cliente.get("/versiones").json() if v["nombre"] == NOMBRE_A)
    nueva = cliente.post("/procesar", files=_subir(archivos_ejemplo("B")),
                         data={"nombre": "Prueba", "comparar_con": str(id_a)}).json()["id"]
    otra = cliente.post("/procesar", files=_subir(archivos_ejemplo("B")),
                        data={"nombre": "Otra", "comparar_con": str(nueva)}).json()["id"]
    assert cliente.delete(f"/versiones/{nueva}").status_code == 204
    assert cliente.get(f"/versiones/{nueva}").status_code == 404
    assert nueva not in {v["id"] for v in cliente.get("/versiones").json()}
    # La versión que se comparaba con la borrada sigue abriéndose, ya sin comparación.
    detalle = cliente.get(f"/versiones/{otra}")
    assert detalle.status_code == 200 and detalle.json()["comparacion"] is None
    r = cliente.delete(f"/versiones/{nueva}")
    assert r.status_code == 404 and "No existe la versión" in r.json()["detalle"]


def test_versiones_de_ejemplo_no_se_borran(cliente):
    id_a = next(v["id"] for v in cliente.get("/versiones").json() if v["nombre"] == NOMBRE_A)
    r = cliente.delete(f"/versiones/{id_a}")
    assert r.status_code == 400
    assert r.json()["detalle"] == "Las versiones de ejemplo no se pueden borrar"
    assert cliente.get(f"/versiones/{id_a}").status_code == 200
