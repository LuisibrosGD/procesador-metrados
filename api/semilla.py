"""Versiones de ejemplo para que el historial no arranque vacío."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from api.db import (BorradorDB, VersionDB, agregar_fila, crear_borrador,
                    guardar_resultado)
from procesador.pipeline import archivos_ejemplo, precios_ejemplo, procesar
from procesador.registro import FilaRegistro

NOMBRE_A = "Entrega 1 – planos rev. A"
NOMBRE_B = "Entrega 2 – planos rev. B"
NOMBRE_BORRADOR_EJEMPLO = "Ampliación azotea – registro manual"

# Filas de una ampliación de azotea del "Edificio Multifamiliar Demo" (datos ficticios).
FILAS_BORRADOR_EJEMPLO = [
    FilaRegistro("03.01", "Viga VA-1 eje A (azotea)", veces=2, largo=4.5, ancho=0.25, alto=0.40),
    FilaRegistro("03.02", "Acero en vigas VA-1", cantidad=186.5),
    FilaRegistro("03.03", "Encofrado de vigas VA-1", veces=2, largo=4.5, ancho=0.90),
    FilaRegistro("05.01", "Muro de cerco de azotea eje 1", largo=12.0, ancho=1.10),
    FilaRegistro("06.04", "Derrames de vanos de ventana", largo=9.6),
    FilaRegistro("08.01", "Puerta de acceso a azotea", cantidad=2),
]


def sembrar(s: Session) -> None:
    _sembrar_versiones(s)
    _sembrar_borrador(s)


def _sembrar_borrador(s: Session) -> None:
    if s.scalar(select(BorradorDB.id).where(BorradorDB.es_ejemplo.is_(True)).limit(1)) is not None:
        return
    borrador_id = crear_borrador(s, NOMBRE_BORRADOR_EJEMPLO, es_ejemplo=True)
    for fila in FILAS_BORRADOR_EJEMPLO:
        agregar_fila(s, borrador_id, fila)


def _sembrar_versiones(s: Session) -> None:
    if s.scalar(select(VersionDB.id).where(VersionDB.es_ejemplo.is_(True)).limit(1)) is not None:
        return
    precios = precios_ejemplo()
    resultado_a = procesar(archivos_ejemplo("A"), precios, NOMBRE_A)
    id_a = guardar_resultado(s, resultado_a, es_ejemplo=True)
    resultado_b = procesar(archivos_ejemplo("B"), precios, NOMBRE_B,
                           anterior=(NOMBRE_A, resultado_a.partidas))
    guardar_resultado(s, resultado_b, es_ejemplo=True, comparado_con=id_a)
