"""Lectura de metrados desde un PDF con tablas."""
from __future__ import annotations

import re
from io import BytesIO

import pdfplumber

from procesador import limites
from procesador.lectura_tabla import especialidad_desde_nombre, leer_tabla
from procesador.modelos import ArchivoEntrada, FilaMetrado, Observacion

_ESPECIALIDAD = re.compile(r"Especialidad\s*:[ \t]*(\S[^\n]*)", re.IGNORECASE)


def leer_pdf(archivo: ArchivoEntrada) -> tuple[list[FilaMetrado], list[Observacion]]:
    """Une las tablas de todas las páginas en una sola y la lee con `leer_tabla`."""
    filas_tabla: list[list[object]] = []
    texto_total = ""
    especialidad_texto: str | None = None
    obs_paginas: list[Observacion] = []
    with pdfplumber.open(BytesIO(archivo.contenido)) as pdf:
        paginas = pdf.pages
        if len(paginas) > limites.MAX_PAGINAS_PDF:
            obs_paginas.append(Observacion(
                archivo.nombre, "PDF", None, None, "error",
                f"El PDF tiene {len(paginas)} páginas; "
                f"solo se leyeron las primeras {limites.MAX_PAGINAS_PDF}"))
            paginas = paginas[:limites.MAX_PAGINAS_PDF]
        for n, pagina in enumerate(paginas):
            texto = pagina.extract_text() or ""
            texto_total += texto
            if n == 0:
                m = _ESPECIALIDAD.search(texto)
                if m:
                    especialidad_texto = m.group(1).strip()
            for tabla in pagina.extract_tables():
                filas_tabla.extend(list(fila) for fila in tabla)

    if not texto_total.strip():
        return [], obs_paginas + [Observacion(
            archivo.nombre, "PDF", None, None, "error", "PDF sin texto (¿escaneado?)")]

    if especialidad_texto:
        filas_tabla.insert(0, ["Especialidad:", especialidad_texto])
    filas, obs = leer_tabla(filas_tabla, archivo.nombre, "PDF",
                            especialidad_desde_nombre(archivo.nombre))
    return filas, obs_paginas + obs
