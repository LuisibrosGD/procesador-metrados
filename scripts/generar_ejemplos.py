"""Genera los archivos de `datos_ejemplo/` (Edificio Multifamiliar Demo, datos ficticios)."""
from __future__ import annotations

from pathlib import Path

from fpdf import FPDF
from openpyxl import Workbook
from openpyxl.styles import Font

RAIZ = Path(__file__).resolve().parent.parent / "datos_ejemplo"
PROYECTO = "Edificio Multifamiliar Demo"

# (código, descripción, unidad, cantidad, precio unitario en S/ o None si falta a propósito)
CAPITULOS_ESTRUCTURAS = {
    "01": "CIMENTACIÓN", "02": "COLUMNAS", "03": "VIGAS", "04": "LOSAS ALIGERADAS",
}
ESTRUCTURAS = [
    ("01.01", "Excavación de zanjas para cimientos", "M3", 185.40, 42.50),
    ("01.02", "Solado de concreto e=4\" mezcla 1:12", "M2", 96.00, 38.00),
    ("01.03", "Concreto f'c=210 kg/cm² en zapatas", "M3", 58.20, 478.00),
    ("01.04", "Acero corrugado fy=4200 kg/cm² en zapatas", "Kg.", 3180.00, 5.40),
    ("02.01", "Concreto f'c=210 kg/cm² en columnas", "M3", 62.50, 495.00),
    ("02.02", "Acero corrugado fy=4200 kg/cm² en columnas", "Kg.", 4820.50, 5.60),
    ("02.03", "Encofrado y desencofrado de columnas", "M2", 410.00, 58.00),
    ("03.01", "Concreto f'c=210 kg/cm² en vigas", "M3", 71.80, 492.00),
    ("03.02", "Acero corrugado fy=4200 kg/cm² en vigas", "Kg.", 6240.00, 5.60),
    ("03.03", "Encofrado y desencofrado de vigas", "M2", 520.30, 62.00),
    ("04.01", "Concreto f'c=210 kg/cm² en losas aligeradas", "M3", 94.60, 486.00),
    ("04.02", "Acero corrugado fy=4200 kg/cm² en losas", "Kg.", 5710.00, 5.50),
    ("04.03", "Encofrado y desencofrado de losas", "M2", 685.00, 52.00),
    ("04.04", "Ladrillo hueco de arcilla 15x30x30 para techo", "und", 8420.00, 3.10),
]
CODIGO_TOTAL_DESCUADRADO = "03.02"   # su Total no coincide con la suma de sus parciales
CODIGO_PARCIAL_TEXTO = "04.03"       # un parcial escrito como texto
CODIGO_TOTAL_TEXTO = "02.02"         # el Total escrito como texto "4,820.50"

CAPITULOS_ARQUITECTURA = {
    "05": "MUROS Y TABIQUES", "06": "REVOQUES Y ENLUCIDOS", "07": "PISOS Y PAVIMENTOS",
    "08": "CARPINTERÍA Y CERRAJERÍA", "09": "PINTURA",
}
ARQUITECTURA = [
    ("05.01", "Muro de ladrillo King Kong de soga", "m2", 612.40, 78.50),
    ("05.02", "Muro de ladrillo King Kong de cabeza", "m2", 84.20, 112.00),
    ("05.03", "Tabiquería de drywall con perfiles metálicos", "m2", 238.00, 68.00),
    ("06.01", "Tarrajeo de muros interiores con mortero 1:5", "m2", 1185.60, 26.50),
    ("06.02", "Tarrajeo de muros exteriores con mortero 1:5", "m2", 540.80, 29.00),
    ("06.03", "Tarrajeo de cielorrasos", "m2", 690.00, 31.00),
    ("06.04", "Derrames de vanos", "m", 312.50, 17.50),
    ("06.05", "Vestidura de derrames con mortero 1:4", "m", 128.00, 19.00),
    ("07.01", "Contrapiso de 48 mm", "m2", 702.00, 34.00),
    ("07.02", "Piso de porcelanato 60x60 en sala y dormitorios", "m2", 610.00, 115.00),
    ("07.03", "Piso de cerámico 45x45 en cocinas y lavanderías", "m2", 92.00, 68.00),
    ("07.04", "Zócalo de porcelanato h=10 cm", "m", 385.00, 24.00),
    ("07.05", "Piso de cemento pulido en estacionamiento", "m2", 210.00, 42.00),
    ("08.01", "Puerta contraplacada de 0.90 x 2.10 m", "und", 34.00, 420.00),
    ("08.02", "Ventana de aluminio con vidrio de 6 mm", "m2", 142.50, 285.00),
    ("08.03", "Cerradura de embutir para puerta interior", "und", 34.00, 85.00),
    ("08.04", "Baranda metálica en escalera", "m", 46.00, 235.00),
    ("09.01", "Pintura látex en muros interiores (2 manos)", "m2", 1185.60, 14.50),
    ("09.02", "Pintura látex en muros exteriores (2 manos)", "m2", 540.80, 16.50),
    ("09.03", "Pintura látex en cielorrasos (2 manos)", "m2", 690.00, 15.00),
    ("09.04", "Pintura esmalte en carpintería metálica", "m2", 38.00, 22.00),
]
CODIGO_NEGATIVO = ("06.03", -690.00)    # en el archivo se escribe con signo menos
CODIGO_SIN_UNIDAD = "09.04"

CAPITULOS_INSTALACIONES = {
    "10": "AGUA FRÍA", "11": "DESAGÜE Y VENTILACIÓN",
    "12": "INSTALACIONES ELÉCTRICAS", "13": "CANALIZACIONES Y PUESTA A TIERRA",
}
INSTALACIONES = [
    ("10.01", "Salida de agua fría con tubería PVC-SAP de 1/2\"", "pto", 96.00, 62.00),
    ("10.02", "Tubería PVC-SAP de 1/2\" para agua fría", "m", 410.00, 14.50),
    ("10.03", "Tubería PVC-SAP de 3/4\" para agua fría", "m", 265.00, 18.50),
    ("10.04", "Válvula de compuerta de bronce de 1/2\"", "und", 34.00, 48.00),
    ("11.01", "Salida de desagüe con tubería PVC-SAL de 2\"", "pto", 88.00, 58.00),
    ("11.02", "Tubería PVC-SAL de 4\" para desagüe", "m", 195.00, 32.00),
    ("11.03", "Tubería PVC-SAL de 2\" para desagüe", "m", 320.00, 17.00),
    ("11.04", "Registro roscado de bronce de 4\"", "und", 22.00, 38.00),
    ("11.05", "Sumidero de bronce de 2\"", "und", 30.00, 29.00),
    ("12.01", "Salida para alumbrado de techo", "pto", 142.00, 78.00),
    ("12.02", "Salida para tomacorriente doble con tierra", "pto", 168.00, 85.00),
    ("12.03", "Salida para interruptor simple", "pto", 74.00, 70.00),
    ("12.04", "Tablero de distribución monofásico de 12 polos", "und", 12.00, 520.00),
    ("12.05", "Salida para comunicaciones (TV y teléfono)", "pto", 58.00, 82.00),
    ("13.01", "Tubería PVC-P de 20 mm para electricidad", "m", 1150.00, 4.80),
    ("13.02", "Cable THW de 2.5 mm² en canalización", "m", 3600.00, 2.60),
    ("13.03", "Pozo de puesta a tierra", "und", 2.00, None),   # sin precio a propósito
    ("13.04", "Luminaria LED de 18 W para techo", "und", 142.00, 46.00),
]
PTOS_PDF = {"m2": "m2", "m3": "m3"}  # el PDF usa fuentes latin-1: se escribe m2/m3

# Cambios de la rev. B respecto de la rev. A
B_AUMENTA = {"02.01": 12.0}            # +12 m³ de concreto en columnas
B_DISMINUYE = {"09.01": 1020.40}       # menos pintura interior (cantidad nueva)
B_ELIMINA = {"06.05"}                  # vestidura de derrames
B_NUEVAS = [("07.06", "Enchape de cerámico en baños", "m2", 74.50, 62.00)]
B_ARQUITECTURA_ANTES = "07.05"         # la partida nueva se inserta tras esta


def _revision(partidas: list[tuple], revision: str, nueva_en: str | None = None) -> list[tuple]:
    if revision == "A":
        return list(partidas)
    salida = []
    for p in partidas:
        cod = p[0]
        if cod in B_ELIMINA:
            continue
        if cod in B_AUMENTA:
            p = (*p[:3], round(p[3] + B_AUMENTA[cod], 2), p[4])
        if cod in B_DISMINUYE:
            p = (*p[:3], B_DISMINUYE[cod], p[4])
        salida.append(p)
        if nueva_en and cod == nueva_en:
            salida.extend(B_NUEVAS)
    return salida


def _por_capitulo(partidas: list[tuple]) -> dict[str, list[tuple]]:
    grupos: dict[str, list[tuple]] = {}
    for p in partidas:
        grupos.setdefault(p[0].split(".")[0], []).append(p)
    return grupos


def _escribir_xlsx(wb: Workbook, ruta: Path) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    wb.save(ruta)


def _num(n: float) -> str:
    return f"{n:,.2f}"


def generar_estructuras(revision: str, ruta: Path) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Estructuras"
    ws.append([f"Proyecto: {PROYECTO}"])
    ws.append(["Especialidad: Estructuras"])
    ws.append([f"Metrado de estructuras - Revisión {revision}"])
    ws.append([])
    ws.append(["Item", "Descripción", "Und.", "Elemento", "Nivel", "Parcial", "Total"])
    for c in ws[5]:
        c.font = Font(bold=True)
    elementos = {"01": "Zapatas", "02": "Columnas", "03": "Vigas", "04": "Losa aligerada"}
    pisos = ("Piso 1", "Piso 2", "Piso 3")
    fracciones = (0.4, 0.35, 0.25)
    for cap, titulo in CAPITULOS_ESTRUCTURAS.items():
        ws.append([cap, titulo])
        for cod, desc, uni, cant, _ in _por_capitulo(_revision(ESTRUCTURAS, revision))[cap]:
            parciales = [round(cant * f, 2) for f in fracciones[:-1]]
            parciales.append(round(cant - sum(parciales), 2))
            total: object = cant
            if cod == CODIGO_TOTAL_DESCUADRADO:
                parciales[-1] = round(parciales[-1] + 3.5, 2)   # los parciales suman 3.5 de más
            if cod == CODIGO_TOTAL_TEXTO:
                total = _num(cant)
            ws.append([cod, desc, uni, None, None, None, total])
            for i, (piso, parcial) in enumerate(zip(pisos, parciales)):
                valor: object = parcial
                if cod == CODIGO_PARCIAL_TEXTO and i == 0:
                    valor = f" {parcial:.2f} "
                ws.append([None, None, None, elementos[cap], piso, valor, None])
    for col, ancho in zip("ABCDEFG", (8, 52, 7, 16, 10, 12, 12)):
        ws.column_dimensions[col].width = ancho
    _escribir_xlsx(wb, ruta)


def generar_arquitectura(revision: str, ruta: Path) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Arquitectura"
    ws.append(["Item", "Descripción", "Und", "Metrado"])
    for c in ws[1]:
        c.font = Font(bold=True)
    partidas = _revision(ARQUITECTURA, revision, nueva_en=B_ARQUITECTURA_ANTES)
    for cap, titulo in CAPITULOS_ARQUITECTURA.items():
        ws.append([cap, titulo])
        for cod, desc, uni, cant, _ in _por_capitulo(partidas)[cap]:
            if cod == CODIGO_NEGATIVO[0]:
                cant = CODIGO_NEGATIVO[1]
            if cod == CODIGO_SIN_UNIDAD:
                uni = None
            ws.append([cod, desc, uni, cant])
        if cap == "07":
            ws.append([])   # fila vacía
    for col, ancho in zip("ABCD", (8, 52, 7, 12)):
        ws.column_dimensions[col].width = ancho
    _escribir_xlsx(wb, ruta)


def generar_instalaciones(revision: str, ruta: Path) -> None:
    pdf = FPDF()
    pdf.set_auto_page_break(False)
    anchos = (20, 110, 20, 30)
    por_pagina = 14

    def encabezado() -> None:
        pdf.set_font("Helvetica", "B", 10)
        for texto, ancho in zip(("Item", "Descripción", "Und", "Metrado"), anchos):
            pdf.cell(ancho, 8, texto, border=1)
        pdf.ln()
        pdf.set_font("Helvetica", "", 9)

    pdf.add_page()
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 8, PROYECTO, new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 6, "Especialidad: Instalaciones", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 6, f"Metrado de instalaciones - Revisión {revision}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)
    encabezado()
    filas = 0
    for cap, titulo in CAPITULOS_INSTALACIONES.items():
        lineas = [(cap, titulo, "", "")]
        for cod, desc, uni, cant, _ in _por_capitulo(_revision(INSTALACIONES, revision))[cap]:
            lineas.append((cod, desc, PTOS_PDF.get(uni, uni), f"{cant:,.2f}"))
        for linea in lineas:
            if filas == por_pagina:
                pdf.add_page()
                encabezado()
                filas = 0
            for texto, ancho in zip(linea, anchos):
                pdf.cell(ancho, 7, texto, border=1)
            pdf.ln()
            filas += 1
    ruta.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(ruta))


def generar_precios(ruta: Path) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Precios"
    ws.append(["Lista de precios unitarios - Lima 2026 (ficticios)"])
    ws.append([])
    ws.append(["Código", "Descripción", "Unidad", "Precio unitario (S/)"])
    for c in ws[3]:
        c.font = Font(bold=True)
    unidades = {"M3": "m³", "Kg.": "kg", "M2": "m²", "m2": "m²", "m3": "m³"}
    todas = ESTRUCTURAS + ARQUITECTURA + B_NUEVAS + INSTALACIONES
    for cod, desc, uni, _, precio in todas:
        if precio is None:
            continue
        ws.append([cod, desc, unidades.get(uni, uni), precio])
    for col, ancho in zip("ABCD", (8, 56, 8, 20)):
        ws.column_dimensions[col].width = ancho
    for fila in ws.iter_rows(min_row=4, min_col=4, max_col=4):
        fila[0].number_format = "#,##0.00"
    _escribir_xlsx(wb, ruta)


def main() -> None:
    for rev in ("A", "B"):
        carpeta = RAIZ / f"rev_{rev}"
        generar_estructuras(rev, carpeta / "metrado_estructuras.xlsx")
        generar_arquitectura(rev, carpeta / "metrado_arquitectura.xlsx")
        generar_instalaciones(rev, carpeta / "metrado_instalaciones.pdf")
    generar_precios(RAIZ / "precios.xlsx")
    print(f"Archivos generados en {RAIZ}")


if __name__ == "__main__":
    main()
