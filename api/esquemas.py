"""Conversión de los resultados del motor a JSON (diccionarios listos para FastAPI)."""
from __future__ import annotations

from dataclasses import asdict

from procesador.modelos import Comparacion, Resultado


def comparacion_a_json(c: Comparacion) -> dict:
    return asdict(c)


def resultado_a_json(r: Resultado, version_id: int) -> dict:
    """Detalle de una versión: resumen, presupuesto, observaciones y comparación."""
    return {
        "id": version_id,
        "nombre": r.nombre,
        "fecha": r.fecha.isoformat(),
        "archivos": list(r.archivos),
        "costo_total": r.costo_total,
        "n_partidas": r.n_partidas,
        "costo_por_especialidad": [
            {"especialidad": esp, "costo": costo}
            for esp, costo in r.costo_por_especialidad().items()
        ],
        "partidas": [asdict(p) for p in r.partidas],
        "observaciones": [asdict(o) for o in r.observaciones],
        "comparacion": comparacion_a_json(r.comparacion) if r.comparacion else None,
    }
