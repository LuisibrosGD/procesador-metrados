"""Versiones de ejemplo para que el historial no arranque vacío."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from api.db import VersionDB, guardar_resultado
from procesador.pipeline import archivos_ejemplo, precios_ejemplo, procesar

NOMBRE_A = "Entrega 1 – planos rev. A"
NOMBRE_B = "Entrega 2 – planos rev. B"


def sembrar(s: Session) -> None:
    if s.scalar(select(VersionDB.id).where(VersionDB.es_ejemplo.is_(True)).limit(1)) is not None:
        return
    precios = precios_ejemplo()
    resultado_a = procesar(archivos_ejemplo("A"), precios, NOMBRE_A)
    id_a = guardar_resultado(s, resultado_a, es_ejemplo=True)
    resultado_b = procesar(archivos_ejemplo("B"), precios, NOMBRE_B,
                           anterior=(NOMBRE_A, resultado_a.partidas))
    guardar_resultado(s, resultado_b, es_ejemplo=True, comparado_con=id_a)
