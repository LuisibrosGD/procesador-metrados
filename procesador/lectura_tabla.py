"""De filas crudas (listas de celdas) a FilaMetrado y Observaciones."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable

from procesador import limites
from procesador.limpieza import (
    clave,
    convertir_numero,
    normalizar_texto,
    normalizar_unidad,
)
from procesador.modelos import FilaMetrado, Nivel, Observacion

LIMITE_ENCABEZADO = 20
ORDEN_CANTIDAD = ("total", "metrado", "cantidad", "parcial")

ROLES_METRADO: dict[str, set[str]] = {
    "codigo": {"item", "codigo"},
    "partida": {"partida"},
    "descripcion": {"descripcion"},
    "unidad": {"und", "unidad"},
    "cantidad": set(ORDEN_CANTIDAD),
}

_ESPECIALIDAD = re.compile(r"^especialidad\s*:\s*(.*)$", re.IGNORECASE)


def especialidad_desde_nombre(nombre_archivo: str) -> str:
    base = re.split(r"[\\/]", nombre_archivo)[-1]
    base = re.sub(r"\.[A-Za-z0-9]+$", "", base)
    base = re.sub(r"^metrado[_\s-]*", "", base, flags=re.IGNORECASE)
    palabras = [p for p in re.split(r"[_\s-]+", base) if p]
    if not palabras:
        return "Sin especialidad"
    return " ".join(p.capitalize() for p in palabras)


def encontrar_encabezado(
    filas: list[list[object]],
    roles: dict[str, set[str] | Callable[[str], bool]],
    limite: int = LIMITE_ENCABEZADO,
    valido: Callable[[dict[str, list[int]]], bool] | None = None,
) -> tuple[int, dict[str, list[int]]] | None:
    """Busca en las primeras `limite` filas la primera que cubra todos los roles.

    Cada rol es un conjunto de claves exactas o un predicado sobre la clave.
    Devuelve (índice 0-based de la fila, {rol: [columnas]}) o None. Si se da
    `valido`, decide si el mapa de columnas basta (en lugar de exigir todos los roles).
    """
    for i, fila in enumerate(filas[:limite]):
        mapa: dict[str, list[int]] = {rol: [] for rol in roles}
        for j, celda in enumerate(fila):
            k = clave(celda)
            for rol, claves in roles.items():
                if (claves(k) if callable(claves) else k in claves):
                    mapa[rol].append(j)
        ok = valido(mapa) if valido else all(mapa.values())
        if ok:
            return i, mapa
    return None


def _valido_metrado(mapa: dict[str, list[int]]) -> bool:
    codigo = bool(mapa["codigo"] or mapa["partida"])
    if mapa["codigo"]:
        descripcion = bool(mapa["descripcion"] or mapa["partida"])
    else:
        descripcion = bool(mapa["descripcion"])
    return codigo and descripcion and bool(mapa["unidad"]) and bool(mapa["cantidad"])


def _vacia(fila: list[object]) -> bool:
    return all(normalizar_texto(c) == "" for c in fila)


def _claves_fila(fila: list[object]) -> list[str]:
    claves = [clave(c) for c in fila]
    while claves and claves[-1] == "":
        claves.pop()
    return claves


def _celda(fila: list[object], col: int) -> object:
    return fila[col] if col < len(fila) else None


def _buscar_especialidad(filas: list[list[object]], por_defecto: str) -> str:
    for fila in filas:
        for j, celda in enumerate(fila):
            m = _ESPECIALIDAD.match(normalizar_texto(celda))
            if not m:
                continue
            valor = m.group(1).strip()
            if not valor:
                for otra in fila[j + 1:]:
                    if normalizar_texto(otra):
                        valor = normalizar_texto(otra)
                        break
            if valor:
                return valor
    return por_defecto


@dataclass
class _Partida:
    fila: int
    codigo: str
    descripcion: str
    unidad_original: str
    unidad: str
    propia: float | None
    nivel_propia: Nivel | None
    texto_propia: str
    suma_detalle: float = 0.0
    tiene_detalle: bool = False


def leer_tabla(
    filas: list[list[object]], archivo: str, ubicacion: str, especialidad: str
) -> tuple[list[FilaMetrado], list[Observacion]]:
    hallado = encontrar_encabezado(filas, ROLES_METRADO, valido=_valido_metrado)
    if hallado is None:
        return [], [Observacion(
            archivo, ubicacion, None, None, "error",
            "Hoja sin encabezado reconocible (se necesitan Código, Descripción, Unidad y Cantidad)",
        )]
    idx, mapa = hallado
    encabezado = filas[idx]
    especialidad = _buscar_especialidad(filas[:idx], especialidad)

    if mapa["codigo"]:
        col_cod = mapa["codigo"][0]
        col_desc = (mapa["descripcion"] or mapa["partida"])[0]
    else:
        col_cod = mapa["partida"][0]
        col_desc = mapa["descripcion"][0]
    col_uni = mapa["unidad"][0]
    por_clave = {}
    for j in mapa["cantidad"]:
        por_clave.setdefault(clave(encabezado[j]), j)
    col_cant = next(por_clave[k] for k in ORDEN_CANTIDAD if k in por_clave)
    col_parcial = por_clave.get("parcial")
    col_det = col_parcial if col_parcial is not None and col_parcial != col_cant else col_cant

    claves_enc = _claves_fila(encabezado)
    resultado: list[FilaMetrado] = []
    obs: list[Observacion] = []

    def agregar(nivel: Nivel, fila: int | None, codigo: str | None, msg: str) -> None:
        obs.append(Observacion(archivo, ubicacion, fila, codigo, nivel, msg))

    def cerrar(p: _Partida | None) -> None:
        if p is None:
            return
        if p.propia is not None:
            cantidad = p.propia
        elif p.tiene_detalle:
            cantidad = p.suma_detalle
        else:
            agregar("error", p.fila, p.codigo, "Partida sin cantidad")
            return
        if p.propia is not None and p.tiene_detalle and abs(p.propia - p.suma_detalle) > 0.01:
            agregar("advertencia", p.fila, p.codigo,
                    f"El total ({p.propia:,.2f}) no coincide con la suma de parciales "
                    f"({p.suma_detalle:,.2f}); se usa el total")
        if cantidad < 0:
            agregar("error", p.fila, p.codigo, f"Cantidad negativa ({cantidad:,.2f})")
            return
        if cantidad == 0:
            agregar("advertencia", p.fila, p.codigo, "Cantidad cero")
        if p.unidad_original != p.unidad:
            agregar("info", p.fila, p.codigo,
                    f"Unidad '{p.unidad_original}' normalizada a '{p.unidad}'")
        if p.nivel_propia is not None:
            agregar(p.nivel_propia, p.fila, p.codigo,
                    f"Cantidad '{p.texto_propia}' leída desde texto como {p.propia:,.2f}")
        resultado.append(FilaMetrado(
            especialidad, p.codigo, p.descripcion, p.unidad, cantidad,
            archivo, ubicacion, p.fila,
        ))

    descartada = object()
    actual: _Partida | object | None = None

    for i in range(idx + 1, len(filas)):
        fila = filas[i]
        num = i + 1
        if _vacia(fila) or _claves_fila(fila) == claves_enc:
            continue
        codigo = normalizar_texto(_celda(fila, col_cod))
        if codigo:
            cerrar(actual if isinstance(actual, _Partida) else None)
            unidad_txt = normalizar_texto(_celda(fila, col_uni))
            cant_celda = _celda(fila, col_cant)
            if not unidad_txt and normalizar_texto(cant_celda) == "":
                actual = None
                continue
            unidad = normalizar_unidad(unidad_txt)
            if unidad is None:
                agregar("error", num, codigo, f"Unidad vacía o desconocida: '{unidad_txt}'")
                actual = descartada
                continue
            propia, nivel = convertir_numero(cant_celda)
            if propia is not None and abs(propia) > limites.MAX_CANTIDAD:
                agregar("error", num, codigo,
                        f"Cantidad fuera de rango: '{normalizar_texto(cant_celda)}'; no se suma")
                actual = descartada
                continue
            if propia is None and normalizar_texto(cant_celda):
                agregar("advertencia", num, codigo,
                        f"Cantidad no numérica: '{normalizar_texto(cant_celda)}'")
            actual = _Partida(
                num, codigo, normalizar_texto(_celda(fila, col_desc)), unidad_txt, unidad,
                propia, nivel, normalizar_texto(cant_celda),
            )
        else:
            celda_det = _celda(fila, col_det)
            valor, nivel = convertir_numero(celda_det)
            if valor is not None and abs(valor) > limites.MAX_CANTIDAD:
                agregar("error", num, getattr(actual, "codigo", None),
                        f"Cantidad fuera de rango: '{normalizar_texto(celda_det)}'; no se suma")
                continue
            if valor is None:
                if col_det != col_cant:
                    # sin parcial pero con total en la columna de cantidad: no perderlo en silencio
                    total, _ = convertir_numero(_celda(fila, col_cant))
                    if total is not None and abs(total) <= limites.MAX_CANTIDAD:
                        agregar("error", num, getattr(actual, "codigo", None),
                                f"Fila sin código con cantidad {total:,.2f}; no se suma")
                if normalizar_texto(celda_det) and actual is not descartada:
                    agregar("advertencia", num, getattr(actual, "codigo", None),
                            f"Cantidad no numérica: '{normalizar_texto(celda_det)}'")
                continue
            if actual is None:
                agregar("error", num, None, "Fila de detalle sin partida")
            elif isinstance(actual, _Partida):
                actual.suma_detalle += valor
                actual.tiene_detalle = True
                if nivel is not None:
                    agregar(nivel, num, actual.codigo,
                            f"Parcial '{normalizar_texto(celda_det)}' leído desde texto como {valor:,.2f}")
    cerrar(actual if isinstance(actual, _Partida) else None)
    return resultado, obs
