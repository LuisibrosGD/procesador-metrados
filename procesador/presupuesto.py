"""Lectura de la lista de precios y cruce con las partidas consolidadas."""
from __future__ import annotations

from io import BytesIO

from openpyxl import load_workbook

from procesador import limites
from procesador.lectura_tabla import encontrar_encabezado
from procesador.limpieza import convertir_numero, normalizar_texto, normalizar_unidad
from procesador.modelos import (
    ArchivoEntrada,
    Observacion,
    PartidaConsolidada,
    PartidaPresupuesto,
    Precio,
)


def _es_precio(k: str) -> bool:
    return k.startswith("precio") or k in {"p.u", "pu"}


ROLES_PRECIOS = {
    "codigo": {"codigo", "item"},
    "descripcion": {"descripcion"},
    "unidad": {"unidad", "und"},
    "precio": _es_precio,
}


def leer_precios(archivo: ArchivoEntrada) -> tuple[dict[str, Precio], list[Observacion]]:
    try:
        libro = load_workbook(BytesIO(archivo.contenido), data_only=True, read_only=True)
    except Exception:
        return {}, [Observacion(archivo.nombre, "", None, None, "error",
                                "No se pudo abrir el Excel de precios")]
    try:
        hoja = libro.worksheets[0]
        ubicacion = normalizar_texto(hoja.title)
        filas, obs_lectura = limites.leer_hoja_acotada(hoja, archivo.nombre, ubicacion)
    finally:
        libro.close()

    hallado = encontrar_encabezado(filas, ROLES_PRECIOS)
    if hallado is None:
        return {}, obs_lectura + [Observacion(
            archivo.nombre, ubicacion, None, None, "error",
            "Excel de precios sin encabezado reconocible")]
    idx, mapa = hallado
    c_cod, c_desc, c_uni, c_pre = (mapa[r][0] for r in ("codigo", "descripcion", "unidad", "precio"))

    def celda(fila: list[object], col: int) -> object:
        return fila[col] if col < len(fila) else None

    precios: dict[str, Precio] = {}
    obs: list[Observacion] = list(obs_lectura)
    for i in range(idx + 1, len(filas)):
        fila = filas[i]
        codigo = normalizar_texto(celda(fila, c_cod))
        if not codigo:
            continue
        crudo = celda(fila, c_pre)
        valor, nivel = convertir_numero(crudo)
        if valor is not None and valor > limites.MAX_CANTIDAD:
            obs.append(Observacion(
                archivo.nombre, ubicacion, i + 1, codigo, "error",
                f"Precio fuera de rango ('{normalizar_texto(crudo)}'); se omite la fila"))
            continue
        if valor is None or valor < 0:
            motivo = "negativo" if valor is not None else "no numérico"
            obs.append(Observacion(
                archivo.nombre, ubicacion, i + 1, codigo, "error",
                f"Precio {motivo} ('{normalizar_texto(crudo)}'); se omite la fila"))
            continue
        if nivel is not None:
            obs.append(Observacion(
                archivo.nombre, ubicacion, i + 1, codigo, nivel,
                f"Precio '{normalizar_texto(crudo)}' leído desde texto como {valor:,.2f}"))
        if codigo in precios:
            obs.append(Observacion(
                archivo.nombre, ubicacion, i + 1, codigo, "advertencia",
                f"Código {codigo} repetido en la lista de precios; se usa el último"))
        unidad_txt = normalizar_texto(celda(fila, c_uni))
        unidad = normalizar_unidad(unidad_txt) or unidad_txt
        precios[codigo] = Precio(codigo, normalizar_texto(celda(fila, c_desc)), unidad, valor)
    return precios, obs


def presupuestar(
    partidas: list[PartidaConsolidada], precios: dict[str, Precio]
) -> tuple[list[PartidaPresupuesto], list[Observacion]]:
    resultado: list[PartidaPresupuesto] = []
    obs: list[Observacion] = []
    for p in partidas:
        precio = precios.get(normalizar_texto(p.codigo))
        if precio is None:
            obs.append(Observacion("(lista de precios)", "", None, p.codigo, "advertencia",
                                   f"Partida {p.codigo} sin precio unitario"))
            unitario, parcial = None, 0.0
        elif precio.unidad != p.unidad:
            obs.append(Observacion(
                "(lista de precios)", "", None, p.codigo, "advertencia",
                f"Unidad del metrado ({p.unidad}) distinta a la del precio ({precio.unidad})"))
            unitario, parcial = precio.precio_unitario, 0.0
        else:
            unitario, parcial = precio.precio_unitario, p.cantidad * precio.precio_unitario
        resultado.append(PartidaPresupuesto(
            p.especialidad, p.codigo, p.descripcion, p.unidad, p.cantidad,
            unitario, parcial, p.n_filas))
    return resultado, obs
