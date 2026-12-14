import openpyxl

from cli import main
from procesador.pipeline import RUTA_EJEMPLOS


def _rev(r):
    return str(RUTA_EJEMPLOS / f"rev_{r}")


def test_cli_rev_A(tmp_path, capsys):
    salida = tmp_path / "nueva" / "resumen.xlsx"
    codigo = main([_rev("A"), "--salida", str(salida), "--nombre", "Rev A"])
    assert codigo == 0
    assert salida.exists()
    texto = capsys.readouterr().out
    assert "S/" in texto
    assert "metrado_arquitectura.xlsx" in texto
    assert str(salida) in texto


def test_cli_comparar(tmp_path):
    a = tmp_path / "a.xlsx"
    b = tmp_path / "b.xlsx"
    assert main([_rev("A"), "--salida", str(a), "--nombre", "Rev A"]) == 0
    assert main([_rev("B"), "--salida", str(b), "--nombre", "Rev B",
                 "--comparar-con", str(a)]) == 0
    assert "Comparación" in openpyxl.load_workbook(b).sheetnames


def test_cli_carpeta_inexistente(tmp_path, capsys):
    assert main([str(tmp_path / "no_existe")]) == 2
    assert capsys.readouterr().err


def test_cli_carpeta_sin_archivos(tmp_path, capsys):
    assert main([str(tmp_path)]) == 2
    assert "No hay archivos" in capsys.readouterr().err


def test_cli_comparar_con_invalido(tmp_path, capsys):
    malo = tmp_path / "malo.xlsx"
    malo.write_text("no es un xlsx")
    assert main([_rev("A"), "--salida", str(tmp_path / "s.xlsx"),
                 "--comparar-con", str(malo)]) == 2
    assert "--comparar-con" in capsys.readouterr().err
    assert main([_rev("A"), "--comparar-con", str(tmp_path / "falta.xlsx")]) == 2


def test_cli_comparar_con_sin_hoja_presupuesto(tmp_path, capsys):
    otro = tmp_path / "otro.xlsx"
    openpyxl.Workbook().save(otro)
    assert main([_rev("A"), "--comparar-con", str(otro)]) == 2
    assert capsys.readouterr().err


def test_cli_precios_inexistente(tmp_path, capsys):
    assert main([_rev("A"), "--precios", str(tmp_path / "falta.xlsx")]) == 2
    assert "--precios" in capsys.readouterr().err


def test_cli_error_al_escribir(tmp_path, capsys, monkeypatch):
    def falla(self, datos):
        raise PermissionError("bloqueado")
    monkeypatch.setattr("pathlib.Path.write_bytes", falla)
    # la lectura usa read_bytes; solo se simula la escritura
    assert main([_rev("A"), "--salida", str(tmp_path / "s.xlsx")]) == 2
    assert "No se pudo escribir" in capsys.readouterr().err
