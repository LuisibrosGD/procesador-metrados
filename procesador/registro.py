"""Registro manual de metrados: cálculo de parciales y conversión a filas del motor."""
from __future__ import annotations

from dataclasses import dataclass

from procesador.limites import MAX_CANTIDAD
from procesador.limpieza import normalizar_texto, normalizar_unidad, orden_codigo
from procesador.modelos import FilaMetrado, Observacion, Precio

_MEDIDAS = ("largo", "ancho", "alto", "cantidad")
_POR_UNIDAD = {
    "m": ("largo",),
    "m²": ("largo", "ancho"),
    "m³": ("largo", "ancho", "alto"),
}
_ESPECIALIDADES = (
    (1, 4, "Estructuras"),
    (5, 9, "Arquitectura"),
    (10, 13, "Instalaciones"),
)


@dataclass
class FilaRegistro:
    codigo: str
    elemento: str
    veces: float = 1.0
    largo: float | None = None
    ancho: float | None = None
    alto: float | None = None
    cantidad: float | None = None


@dataclass
class PartidaCatalogo:
    codigo: str
    descripcion: str
    unidad: str
    precio_unitario: float
    especialidad: str


def especialidad_de_codigo(codigo: str) -> str:
    capitulo = normalizar_texto(codigo).split(".")[0]
    if capitulo.isdecimal() and len(capitulo) <= 6:
        numero = int(capitulo)
        for desde, hasta, nombre in _ESPECIALIDADES:
            if desde <= numero <= hasta:
                return nombre
    return "Sin especialidad"


def medidas_requeridas(unidad: str) -> tuple[str, ...]:
    return _POR_UNIDAD.get(normalizar_unidad(unidad) or "", ("cantidad",))


def _lista(nombres: list[str]) -> str:
    if len(nombres) == 1:
        return nombres[0]
    return ", ".join(nombres[:-1]) + " y " + nombres[-1]


def _valida(valor: object) -> bool:
    return (isinstance(valor, (int, float)) and not isinstance(valor, bool)
            and 0 < valor <= MAX_CANTIDAD)


def calcular_parcial(unidad: str, fila: FilaRegistro) -> float:
    requeridas = medidas_requeridas(unidad)
    faltan = [m for m in requeridas if getattr(fila, m) is None]
    if faltan:
        raise ValueError(
            f"Para {unidad} se necesitan {_lista(list(requeridas))}")
    sobran = [m for m in _MEDIDAS if m not in requeridas and getattr(fila, m) is not None]
    if sobran:
        raise ValueError(
            f"Para {unidad} no se usa {_lista(sobran)}"
            f" (solo {_lista(list(requeridas))})")
    for nombre in ("veces", *requeridas):
        if not _valida(getattr(fila, nombre)):
            raise ValueError(
                f"La medida «{nombre}» debe ser mayor que 0 y no superar {MAX_CANTIDAD:,.0f}")
    parcial = float(fila.veces)
    for nombre in requeridas:
        parcial *= float(getattr(fila, nombre))
    if parcial > MAX_CANTIDAD:
        raise ValueError(f"El parcial resultante supera {MAX_CANTIDAD:,.0f}")
    return parcial


def catalogo_desde_precios(precios: dict[str, Precio]) -> list[PartidaCatalogo]:
    catalogo = [
        PartidaCatalogo(p.codigo, p.descripcion, p.unidad, p.precio_unitario,
                        especialidad_de_codigo(p.codigo))
        for p in precios.values()
    ]
    catalogo.sort(key=lambda p: orden_codigo(p.codigo))
    return catalogo


def filas_desde_registro(
    nombre: str, filas: list[FilaRegistro], catalogo: list[PartidaCatalogo]
) -> tuple[list[FilaMetrado], list[Observacion]]:
    archivo = f"Registro: {nombre}"
    por_codigo = {p.codigo: p for p in catalogo}
    resultado: list[FilaMetrado] = []
    observaciones: list[Observacion] = []
    for i, fila in enumerate(filas):
        partida = por_codigo.get(fila.codigo)
        if partida is None:
            observaciones.append(Observacion(
                archivo, fila.elemento, i + 1, fila.codigo, "error",
                f"Partida {fila.codigo} no está en el catálogo"))
            continue
        try:
            parcial = calcular_parcial(partida.unidad, fila)
        except ValueError as exc:
            observaciones.append(Observacion(
                archivo, fila.elemento, i + 1, fila.codigo, "error", str(exc)))
            continue
        resultado.append(FilaMetrado(
            especialidad=partida.especialidad, codigo=partida.codigo,
            descripcion=partida.descripcion,
            unidad=normalizar_unidad(partida.unidad) or partida.unidad,
            cantidad=parcial, archivo=archivo, ubicacion=fila.elemento, fila=i + 1))
    return resultado, observaciones
