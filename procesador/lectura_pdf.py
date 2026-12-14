"""Lectura de metrados desde un PDF con tablas."""
from __future__ import annotations

import re
from io import BytesIO

import pdfplumber

from procesador.lectura_tabla import especialidad_desde_nombre, leer_tabla
from procesador.modelos import ArchivoEntrada, FilaMetrado, Observacion

_ESPECIALIDAD = re.compile(r"Especialidad\s*:[ \t]*(\S[^\n]*)", re.IGNORECASE)


def leer_pdf(archivo: ArchivoEntrada) -> tuple[list[FilaMetrado], list[Observacion]]:
    """Une las tablas de todas las páginas en una sola y la lee con `leer_tabla`."""
    filas_tabla: list[list[object]] = []
    texto_total = ""
    especialidad_texto: str | None = None
    with pdfplumber.open(BytesIO(archivo.contenido)) as pdf:
        for n, pagina in enumerate(pdf.pages):
            texto = pagina.extract_text() or ""
            texto_total += texto
            if n == 0:
                m = _ESPECIALIDAD.search(texto)
                if m:
                    especialidad_texto = m.group(1).strip()
            for tabla in pagina.extract_tables():
                filas_tabla.extend(list(fila) for fila in tabla)

    if not texto_total.strip():
        return [], [Observacion(
            archivo.nombre, "PDF", None, None, "error", "PDF sin texto (¿escaneado?)")]

    if especialidad_texto:
        filas_tabla.insert(0, ["Especialidad:", especialidad_texto])
    return leer_tabla(filas_tabla, archivo.nombre, "PDF",
                      especialidad_desde_nombre(archivo.nombre))
