"""Consolidación de filas de metrado y validaciones entre filas."""
from __future__ import annotations

import pandas as pd

from procesador.limpieza import orden_codigo
from procesador.modelos import FilaMetrado, Observacion, PartidaConsolidada


def _advertencia(codigo: str, mensaje: str) -> Observacion:
    return Observacion("(varios)", "", None, codigo, "advertencia", mensaje)


def consolidar(
    filas: list[FilaMetrado],
) -> tuple[list[PartidaConsolidada], list[Observacion]]:
    if not filas:
        return [], []

    df = pd.DataFrame(
        [
            (f.especialidad, f.codigo, f.descripcion, f.unidad, f.cantidad)
            for f in filas
        ],
        columns=["especialidad", "codigo", "descripcion", "unidad", "cantidad"],
    )
    grupos = df.groupby(["especialidad", "codigo", "unidad"], sort=False, dropna=False).agg(
        cantidad=("cantidad", "sum"),
        n_filas=("cantidad", "size"),
    )
    descripcion_de: dict[tuple[str, str], str] = {}
    for f in filas:
        descripcion_de.setdefault((f.especialidad, f.codigo), f.descripcion)
    partidas = [
        PartidaConsolidada(esp, cod, descripcion_de[(esp, cod)], uni, float(r.cantidad), int(r.n_filas))
        for (esp, cod, uni), r in grupos.iterrows()
    ]

    orden_esp: dict[str, int] = {}
    for f in filas:
        orden_esp.setdefault(f.especialidad, len(orden_esp))
    menor: dict[str, tuple] = {}
    for p in partidas:
        c = orden_codigo(p.codigo)
        if p.especialidad not in menor or c < menor[p.especialidad]:
            menor[p.especialidad] = c
    partidas.sort(key=lambda p: (menor[p.especialidad], orden_esp[p.especialidad],
                                 orden_codigo(p.codigo)))

    return partidas, _validar(filas)


def _validar(filas: list[FilaMetrado]) -> list[Observacion]:
    observaciones: list[Observacion] = []

    # Unidades y descripciones distintas dentro de una misma (especialidad, código).
    por_clave: dict[tuple[str, str], list[FilaMetrado]] = {}
    for f in filas:
        por_clave.setdefault((f.especialidad, f.codigo), []).append(f)
    for (_, codigo), grupo in por_clave.items():
        unidades = list(dict.fromkeys(f.unidad for f in grupo))
        if len(unidades) > 1:
            observaciones.append(_advertencia(
                codigo,
                f"Partida {codigo} con unidades distintas: "
                f"{', '.join(unidades)}; se suman por separado",
            ))
        descripciones = list(dict.fromkeys(f.descripcion for f in grupo))
        if len(descripciones) > 1:
            observaciones.append(_advertencia(
                codigo,
                f"Partida {codigo} con descripciones distintas; "
                f"se usa '{descripciones[0]}'",
            ))

    # Mismo código en varias especialidades.
    especialidades: dict[str, list[str]] = {}
    for f in filas:
        lista = especialidades.setdefault(f.codigo, [])
        if f.especialidad not in lista:
            lista.append(f.especialidad)
    for codigo, lista in especialidades.items():
        if len(lista) > 1:
            observaciones.append(_advertencia(
                codigo,
                f"Código {codigo} aparece en {', '.join(lista[:-1])} y {lista[-1]}",
            ))

    return observaciones
