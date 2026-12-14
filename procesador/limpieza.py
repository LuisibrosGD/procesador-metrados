"""Normalización de unidades, números, textos y encabezados."""
from __future__ import annotations

import math
import re
import unicodedata

from procesador.modelos import Nivel

_UNIDADES = {
    "m3": "m³", "m³": "m³", "mt3": "m³", "mts3": "m³",
    "m2": "m²", "m²": "m²", "mt2": "m²", "mts2": "m²",
    "m": "m", "ml": "m", "mt": "m", "mts": "m",
    "kg": "kg", "kgs": "kg",
    "und": "und", "u": "und", "un": "und", "unid": "und", "pza": "und", "pieza": "und",
    "glb": "glb", "gl": "glb", "global": "glb",
    "pto": "pto", "pt": "pto", "punto": "pto",
}

_NUMERO = re.compile(r"^[+-]?(\d+(\.\d*)?|\.\d+)$")


def normalizar_texto(valor: object) -> str:
    if valor is None:
        return ""
    texto = re.sub(r"\s+", " ", str(valor))
    texto = "".join(c for c in texto if unicodedata.category(c) not in ("Cc", "Cs"))
    return texto.strip()


def clave(valor: object) -> str:
    texto = unicodedata.normalize("NFD", normalizar_texto(valor).lower())
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    return texto.rstrip(".").strip()


def normalizar_unidad(valor: object) -> str | None:
    texto = normalizar_texto(valor).lower().replace(".", "").replace(" ", "")
    return _UNIDADES.get(texto)


def convertir_numero(valor: object) -> tuple[float | None, Nivel | None]:
    if isinstance(valor, bool):
        return None, None
    if isinstance(valor, (int, float)):
        try:
            numero = float(valor)
        except OverflowError:
            return None, None
        return (numero, None) if math.isfinite(numero) else (None, None)
    if not isinstance(valor, str):
        return None, None
    texto = re.sub(r"\s+", "", valor)
    if not texto:
        return None, None
    nivel: Nivel = "info"
    if "," in texto:
        if "." in texto:
            texto = texto.replace(",", "")
        else:
            partes = texto.split(",")
            if len(partes) == 2 and 1 <= len(partes[1]) <= 2:
                texto = partes[0] + "." + partes[1]
                nivel = "advertencia"
            else:
                texto = texto.replace(",", "")
    if not _NUMERO.match(texto):
        return None, None
    numero = float(texto)
    return (numero, nivel) if math.isfinite(numero) else (None, None)


def orden_codigo(codigo: str) -> tuple:
    partes = normalizar_texto(codigo).split(".")
    if partes and all(p.isdecimal() and len(p) <= 18 for p in partes):
        return tuple(int(p) for p in partes)
    return (float("inf"), normalizar_texto(codigo))
