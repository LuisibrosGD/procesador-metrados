"""Rutas del registro manual de metrados: borradores guardados y su procesamiento.

Reutiliza los ayudantes de `api.main` (errores, lectura acotada de subidas, procesamiento y
guardado de versiones). `crear_router` recibe ese módulo para no importarlo de forma circular.
"""
from __future__ import annotations

import re
from functools import lru_cache
import unicodedata
from dataclasses import asdict
from types import ModuleType
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Path, Response, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from api import db
from procesador.exportar_registro import exportar_borrador
from procesador.limites import MAX_CANTIDAD
from procesador.limpieza import normalizar_texto
from procesador.presupuesto import leer_precios
from procesador.pipeline import precios_ejemplo
from procesador.registro import (FilaRegistro, PartidaCatalogo, calcular_parcial,
                                 catalogo_desde_precios, filas_desde_registro)

MAX_FILAS_BORRADOR = 200
MAX_ELEMENTO = 200
MAX_CODIGO = 20
ID_MAX = 2**31 - 1
IdPath = Annotated[int, Path(ge=1, le=ID_MAX)]
MSG_EJEMPLO = "El borrador de ejemplo no se puede modificar; cree un borrador nuevo"


class BorradorEntrada(BaseModel):
    nombre: str


class FilaEntrada(BaseModel):
    codigo: str
    elemento: str
    veces: float = 1
    largo: float | None = None
    ancho: float | None = None
    alto: float | None = None
    cantidad: float | None = None


@lru_cache(maxsize=1)
def _catalogo_ejemplo() -> tuple[PartidaCatalogo, ...]:
    """Catálogo de la lista de ejemplo; es una tupla para que nadie modifique la caché."""
    return tuple(catalogo_desde_precios(leer_precios(precios_ejemplo())[0]))


def _fila_a_json(fila_id: int, fila: FilaRegistro, por_codigo: dict[str, PartidaCatalogo]) -> dict:
    partida = por_codigo.get(fila.codigo)
    try:
        parcial = calcular_parcial(partida.unidad, fila) if partida else None
    except ValueError:  # fila antigua que ya no cumple las reglas
        parcial = None
    return {
        "id": fila_id, "codigo": fila.codigo,
        "descripcion": partida.descripcion if partida else None,
        "unidad": partida.unidad if partida else None,
        "especialidad": partida.especialidad if partida else None,
        "elemento": fila.elemento, "veces": fila.veces, "largo": fila.largo,
        "ancho": fila.ancho, "alto": fila.alto, "cantidad": fila.cantidad,
        "parcial": parcial,
    }


def _nombre_excel(nombre: str) -> str:
    texto = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode("ascii").lower()
    return f"registro_{re.sub(r'[^a-z0-9]+', '-', texto).strip('-') or 'borrador'}.xlsx"


def crear_router(m: ModuleType) -> APIRouter:
    """`m` es el módulo `api.main`, de donde se toman los ayudantes compartidos."""
    router = APIRouter(tags=["Registro manual"])

    def borrador_o_404(s: Session, borrador_id: int) -> db.BorradorDB:
        borrador = db.obtener_borrador(s, borrador_id)
        if borrador is None:
            raise m._error(404, f"No existe el borrador {borrador_id}")
        return borrador

    def editable_o_404(s: Session, borrador_id: int) -> db.BorradorDB:
        b = borrador_o_404(s, borrador_id)
        if b.es_ejemplo:
            raise m._error(400, MSG_EJEMPLO)
        return b

    def validar(entrada: FilaEntrada) -> FilaRegistro:
        """Sanea la fila y la valida contra el catálogo y la unidad; si falla, 400."""
        codigo = normalizar_texto(entrada.codigo)
        if len(codigo) > MAX_CODIGO:
            raise m._error(400, "Código de partida demasiado largo")
        elemento = normalizar_texto(entrada.elemento)
        if not elemento:
            raise m._error(400, "El elemento es obligatorio")
        if len(elemento) > MAX_ELEMENTO:
            raise m._error(400, f"El elemento no puede superar {MAX_ELEMENTO} caracteres")
        partida = next((p for p in _catalogo_ejemplo() if p.codigo == codigo), None)
        if partida is None:
            raise m._error(400, f"Partida {codigo} no está en el catálogo")
        fila = FilaRegistro(codigo, elemento, entrada.veces, entrada.largo, entrada.ancho,
                            entrada.alto, entrada.cantidad)
        try:
            parcial = calcular_parcial(partida.unidad, fila)
        except ValueError as exc:
            raise m._error(400, str(exc))
        return fila, parcial

    def validar_total(b: db.BorradorDB, fila: FilaRegistro, parcial: float,
                      fila_id: int | None = None) -> None:
        """El total de la partida en el borrador (con la fila nueva o editada) no puede pasar el máximo."""
        partida = next(p for p in _catalogo_ejemplo() if p.codigo == fila.codigo)
        total = parcial
        for f, otra in zip(b.filas, db.filas_de(b)):
            if f.id == fila_id or otra.codigo != fila.codigo:
                continue
            try:
                total += calcular_parcial(partida.unidad, otra)
            except ValueError:
                continue
        if total > MAX_CANTIDAD:
            raise m._error(
                400, f"El total de la partida {fila.codigo} superaría {MAX_CANTIDAD:,.0f}")
    @router.get("/catalogo", summary="Catálogo de partidas",
                description="Partidas de la lista de precios de ejemplo, con su especialidad.")
    def catalogo() -> list[dict]:
        return [asdict(p) for p in _catalogo_ejemplo()]

    @router.get("/borradores", summary="Listar borradores")
    def borradores(s: Session = Depends(m._sesion)) -> list[dict]:
        return db.listar_borradores(s)

    @router.post("/borradores", summary="Crear un borrador")
    def crear(entrada: BorradorEntrada, s: Session = Depends(m._sesion)) -> dict:
        nombre = m._limpiar_nombre(entrada.nombre)
        if not nombre:
            raise m._error(400, "El nombre del borrador es obligatorio")
        borrador_id = db.crear_borrador(s, nombre)
        db.podar_borradores(s)
        return {"id": borrador_id, "nombre": nombre}

    @router.get("/borradores/{borrador_id}", summary="Detalle de un borrador")
    def detalle(borrador_id: IdPath, s: Session = Depends(m._sesion)) -> dict:
        b = borrador_o_404(s, borrador_id)
        por_codigo = {p.codigo: p for p in _catalogo_ejemplo()}
        return {
            "id": b.id, "nombre": b.nombre, "es_ejemplo": b.es_ejemplo,
            "modificado": db._con_zona(b.modificado).isoformat(),
            "filas": [_fila_a_json(f.id, fila, por_codigo)
                      for f, fila in zip(b.filas, db.filas_de(b))],
        }

    @router.post("/borradores/{borrador_id}/filas", summary="Agregar una fila")
    def agregar(borrador_id: IdPath, entrada: FilaEntrada, s: Session = Depends(m._sesion)) -> dict:
        b = editable_o_404(s, borrador_id)
        if len(b.filas) >= MAX_FILAS_BORRADOR:
            raise m._error(400, f"El borrador ya tiene {MAX_FILAS_BORRADOR} filas")
        fila, parcial = validar(entrada)
        validar_total(b, fila, parcial)
        fila_id = db.agregar_fila(s, borrador_id, fila)
        return _fila_a_json(fila_id, fila, {p.codigo: p for p in _catalogo_ejemplo()})

    @router.put("/borradores/{borrador_id}/filas/{fila_id}", summary="Editar una fila")
    def editar(borrador_id: IdPath, fila_id: IdPath, entrada: FilaEntrada,
               s: Session = Depends(m._sesion)) -> dict:
        b = editable_o_404(s, borrador_id)
        fila, parcial = validar(entrada)
        validar_total(b, fila, parcial, fila_id)
        if not db.editar_fila(s, borrador_id, fila_id, fila):
            raise m._error(404, f"No existe la fila {fila_id}")
        return _fila_a_json(fila_id, fila, {p.codigo: p for p in _catalogo_ejemplo()})

    @router.delete("/borradores/{borrador_id}/filas/{fila_id}", status_code=204,
                   summary="Borrar una fila")
    def borrar_fila(borrador_id: IdPath, fila_id: IdPath, s: Session = Depends(m._sesion)) -> Response:
        editable_o_404(s, borrador_id)
        if not db.borrar_fila(s, borrador_id, fila_id):
            raise m._error(404, f"No existe la fila {fila_id}")
        return Response(status_code=204)

    @router.delete("/borradores/{borrador_id}", status_code=204, summary="Borrar un borrador")
    def borrar(borrador_id: IdPath, s: Session = Depends(m._sesion)) -> Response:
        if borrador_o_404(s, borrador_id).es_ejemplo:
            raise m._error(400, "El borrador de ejemplo no se puede borrar")
        db.borrar_borrador(s, borrador_id)
        return Response(status_code=204)

    @router.get("/borradores/{borrador_id}/excel", summary="Exportar el borrador a Excel",
                response_class=Response, responses={200: {"content": {m.TIPO_XLSX: {}}}})
    def excel(borrador_id: IdPath, s: Session = Depends(m._sesion)) -> Response:
        b = borrador_o_404(s, borrador_id)
        contenido = exportar_borrador(b.nombre, db.filas_de(b), list(_catalogo_ejemplo()))
        return Response(contenido, media_type=m.TIPO_XLSX, headers={
            "Content-Disposition": f'attachment; filename="{_nombre_excel(b.nombre)}"'})

    @router.post("/borradores/{borrador_id}/procesar", summary="Procesar un borrador",
                 description="Procesa las filas del borrador (y los archivos que se suban, que "
                             "se mezclan) con la lista de precios indicada o la de ejemplo. "
                             "Guarda la versión en el historial y devuelve lo mismo que `/procesar`.")
    def procesar_borrador(
        borrador_id: IdPath,
        archivos: list[UploadFile] = File(default=[], description="Metrados .xlsx o .pdf (opcional)"),
        precios: UploadFile | None = File(default=None, description="Lista de precios .xlsx (opcional)"),
        nombre: str = Form(default="", description="Nombre de la versión"),
        comparar_con: int | None = Form(default=None, description="Id de la versión a comparar (opcional)"),
        s: Session = Depends(m._sesion),
    ) -> dict:
        b = borrador_o_404(s, borrador_id)
        nombre = m._limpiar_nombre(nombre)
        if not nombre:
            raise m._error(400, "El nombre de la versión es obligatorio")
        if not archivos and not b.filas:
            raise m._error(400, "El borrador no tiene filas")
        entradas = m._leer_subidas(archivos) if archivos else []
        lista_precios = m._leer_precios(precios)
        catalogo_usado = (catalogo_desde_precios(leer_precios(lista_precios)[0])
                          if precios is not None and precios.filename else list(_catalogo_ejemplo()))
        extra = filas_desde_registro(b.nombre, db.filas_de(b), catalogo_usado)
        return m._procesar_y_guardar(s, entradas, lista_precios, nombre, comparar_con,
                                     filas_extra=extra, nombres_extra=[f"Registro: {b.nombre}"])

    return router
