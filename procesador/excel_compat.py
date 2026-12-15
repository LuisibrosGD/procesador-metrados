"""Ajustes al .xlsx que escribe openpyxl para que Excel lo muestre como se diseñó.

1. openpyxl no marca `applyFill`, `applyNumberFormat`, etc. en los estilos de celda, y
   algunas versiones de Excel (comprobado con Microsoft 365 en Windows) ignoran entonces
   los rellenos y formatos de número: los encabezados salen en blanco y los montos sin
   separador de miles.
2. openpyxl no escribe `<ignoredErrors>`, así que Excel marca con un triángulo verde
   cada código como "07.02" ("número almacenado como texto"), que es texto a propósito.
"""
from __future__ import annotations

import re
import zipfile
from io import BytesIO

_APLICAR = 'applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1" '
# Elementos que, según el esquema de la hoja, van después de <ignoredErrors>.
_DESPUES_DE_IGNORED = ("<smartTags", "<drawing", "<legacyDrawing", "<legacyDrawingHF",
                       "<drawingHF", "<picture", "<oleObjects", "<controls",
                       "<webPublishItems", "<tableParts", "<extLst", "</worksheet>")


def _estilos(xml: str) -> str:
    ini, fin = xml.find("<cellXfs"), xml.find("</cellXfs>")
    if ini == -1 or fin == -1:
        return xml
    bloque = re.sub(r"<xf (?![^>]*\bapplyFill=)", "<xf " + _APLICAR, xml[ini:fin])
    return xml[:ini] + bloque + xml[fin:]


def _hoja(xml: str) -> str:
    if "<ignoredErrors" in xml:
        return xml
    m = re.search(r'<dimension ref="([A-Z]+\d+(?::[A-Z]+\d+)?)"', xml)
    rango = m.group(1) if m else "A1:Z1000"
    etiqueta = f'<ignoredErrors><ignoredError sqref="{rango}" numberStoredAsText="1"/></ignoredErrors>'
    posiciones = [p for p in (xml.find(t) for t in _DESPUES_DE_IGNORED) if p != -1]
    pos = min(posiciones) if posiciones else len(xml)
    return xml[:pos] + etiqueta + xml[pos:]


def compatible_con_excel(contenido: bytes) -> bytes:
    """Devuelve el mismo libro con los dos ajustes aplicados."""
    salida = BytesIO()
    with zipfile.ZipFile(BytesIO(contenido)) as origen, \
            zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as destino:
        for item in origen.infolist():
            datos = origen.read(item.filename)
            if item.filename == "xl/styles.xml":
                datos = _estilos(datos.decode("utf-8")).encode("utf-8")
            elif re.fullmatch(r"xl/worksheets/sheet\d+\.xml", item.filename):
                datos = _hoja(datos.decode("utf-8")).encode("utf-8")
            destino.writestr(item, datos)
    return salida.getvalue()
