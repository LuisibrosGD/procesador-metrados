"""Comando de terminal: procesa una carpeta de metrados y escribe el Excel de salida."""
from __future__ import annotations

import argparse
import sys
import zipfile
from pathlib import Path

from procesador.modelos import ArchivoEntrada
from procesador.pipeline import precios_ejemplo, procesar
from procesador.salida_excel import (escribir_excel, leer_presupuesto_excel,
                                     nombre_archivo_salida)

EXTENSIONES = {".xlsx", ".pdf"}


def _configurar_consola() -> None:
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def _error(mensaje: str) -> int:
    print(f"Error: {mensaje}", file=sys.stderr)
    return 2


def _crear_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="cli.py",
        description="Procesa los metrados (.xlsx y .pdf) de una carpeta y genera "
                    "un Excel con presupuesto, observaciones y comparación.")
    p.add_argument("carpeta", help="carpeta con los archivos de metrados")
    p.add_argument("--precios", help="Excel de precios (por defecto, el de ejemplo)")
    p.add_argument("--salida", help="ruta del Excel de salida (por defecto salida/<nombre>)")
    p.add_argument("--comparar-con", dest="comparar_con",
                   help="Excel de salida anterior para comparar")
    p.add_argument("--nombre", help="nombre de la versión (por defecto, el nombre de la carpeta)")
    return p


def main(argv: list[str] | None = None) -> int:
    _configurar_consola()
    args = _crear_parser().parse_args(argv)

    carpeta = Path(args.carpeta)
    if not carpeta.is_dir():
        return _error(f"La carpeta '{carpeta}' no existe.")
    rutas = sorted(r for r in carpeta.iterdir()
                   if r.is_file() and r.suffix.lower() in EXTENSIONES)
    if not rutas:
        return _error(f"No hay archivos .xlsx o .pdf en la carpeta '{carpeta}'.")

    if args.precios:
        ruta_precios = Path(args.precios)
        try:
            precios = ArchivoEntrada(ruta_precios.name, ruta_precios.read_bytes())
        except OSError:
            return _error(f"No se pudo leer el archivo de --precios '{ruta_precios}'.")
    else:
        precios = precios_ejemplo()

    anterior = None
    if args.comparar_con:
        ruta_anterior = Path(args.comparar_con)
        try:
            partidas = leer_presupuesto_excel(ruta_anterior.read_bytes())
        except (ValueError, zipfile.BadZipFile, OSError):
            return _error(f"No se pudo leer el archivo de --comparar-con "
                          f"'{ruta_anterior}': debe ser un Excel de salida válido "
                          f"con la hoja 'Presupuesto'.")
        anterior = (ruta_anterior.name, partidas)

    try:
        archivos = [ArchivoEntrada(r.name, r.read_bytes()) for r in rutas]
    except OSError as exc:
        return _error(f"No se pudo leer '{exc.filename or carpeta}': {exc.strerror or exc}.")
    nombre = args.nombre or carpeta.resolve().name
    resultado = procesar(archivos, precios, nombre, anterior=anterior)

    salida = Path(args.salida) if args.salida else Path("salida") / nombre_archivo_salida(resultado)
    try:
        salida.parent.mkdir(parents=True, exist_ok=True)
        salida.write_bytes(escribir_excel(resultado))
    except OSError:
        return _error(f"No se pudo escribir '{salida}'. ¿Está abierto en Excel?")

    print(f"Archivos leídos ({len(archivos)}): {', '.join(a.nombre for a in archivos)}")
    print(f"Partidas: {resultado.n_partidas}")
    print(f"Costo directo total: S/ {resultado.costo_total:,.2f}")
    niveles = ("info", "advertencia", "error")
    conteo = {n: sum(1 for o in resultado.observaciones if o.nivel == n) for n in niveles}
    print("Observaciones: " + ", ".join(f"{conteo[n]} {n}" for n in niveles))
    print(f"Archivo de salida: {salida}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
