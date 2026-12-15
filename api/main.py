"""API REST del Procesador de Metrados.

Recibe planillas de metrados (.xlsx y .pdf) y, opcionalmente, una lista de precios;
las procesa con el motor del paquete `procesador`, guarda cada versión en un historial
(SQLite local o Postgres) y permite consultarla, compararla y descargarla como Excel.

Los errores de entrada responden con el cuerpo `{"detalle": "mensaje en español"}`.
La documentación interactiva queda en `/docs`.
Los orígenes web permitidos (CORS) salen de la variable `CORS_ORIGINS`, separados por comas.
"""
from __future__ import annotations

import logging
import os
import sys
from contextlib import asynccontextmanager
from dataclasses import replace
from pathlib import Path
from typing import Annotated, Iterator

from fastapi import Depends, FastAPI, File, Form, Query, Request, UploadFile
from fastapi import Path as RutaPath
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException

from api.db import (VersionDB, borrar_version, cargar_resultado, crear_motor, guardar_resultado,
                    listar_versiones, podar, sesion)
from api.registro import crear_router
from api.esquemas import comparacion_a_json, resultado_a_json
from api.semilla import NOMBRE_A, sembrar
from procesador.comparacion import comparar
from procesador.limpieza import normalizar_texto
from procesador.modelos import ArchivoEntrada, FilaMetrado, Observacion, Resultado
from procesador.pipeline import archivos_ejemplo, precios_ejemplo, procesar
from procesador.salida_excel import escribir_excel, nombre_archivo_salida

MAX_BYTES = 5 * 1024 * 1024
MAX_ARCHIVOS = 10
TIPO_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
NOMBRE_EJEMPLO = "Ejemplo – planos rev. B"

DESCRIPCION = (
    "Backend básico para procesar archivos de metrados: lee planillas Excel y PDF, "
    "limpia y valida los datos, consolida las partidas, calcula el presupuesto con una "
    "lista de precios y compara versiones. Cada proceso queda guardado en un historial "
    "y se puede descargar como Excel con formato y gráficos. Los datos son ficticios."
)


MAX_NOMBRE = 120
MAX_ID = 2**31 - 1  # INTEGER de Postgres: un id mayor daría error en la base
ORIGEN_LOCAL = "http://localhost:5173"  # servidor de desarrollo de la interfaz (Vite)
IdVersion = Annotated[int, RutaPath(ge=1, le=MAX_ID)]
IdConsulta = Annotated[int, Query(ge=1, le=MAX_ID)]
registro = logging.getLogger("api")


class ErrorEntrada(HTTPException):
    """Error propio de la API, con mensaje ya en español."""


def _error(codigo: int, detalle: str) -> HTTPException:
    return ErrorEntrada(status_code=codigo, detail=detalle)


def _limpiar_nombre(nombre: str) -> str:
    return normalizar_texto(nombre)[:MAX_NOMBRE].strip()


def _leer_acotado(archivo: UploadFile, nombre: str) -> bytes:
    contenido = archivo.file.read(MAX_BYTES + 1)
    if len(contenido) > MAX_BYTES:
        raise _error(413, f"El archivo {nombre} supera 5 MB")
    return contenido


def _origenes_cors() -> list[str]:
    valor = os.environ.get("CORS_ORIGINS", "")
    # El navegador envía `Origin` sin barra final; una variable vacía cuenta como no definida.
    origenes = [o.strip().rstrip("/") for o in valor.split(",") if o.strip()]
    return origenes or [ORIGEN_LOCAL]


def _respuesta_error_interno(exc: Exception) -> JSONResponse:
    registro.error("Error no controlado", exc_info=exc)
    return JSONResponse({"detalle": "Error interno al procesar la solicitud"}, status_code=500)


def _sesion(request: Request) -> Iterator[Session]:
    with request.app.state.SessionLocal() as s:
        yield s


def _version_o_404(s: Session, version_id: int) -> Resultado:
    resultado = cargar_resultado(s, version_id)
    if resultado is None:
        raise _error(404, f"No existe la versión {version_id}")
    return resultado


def _respuesta_excel(r: Resultado) -> Response:
    return Response(
        escribir_excel(r), media_type=TIPO_XLSX,
        headers={"Content-Disposition": f'attachment; filename="{nombre_archivo_salida(r)}"'})


def _leer_subidas(archivos: list[UploadFile]) -> list[ArchivoEntrada]:
    if not archivos:
        raise _error(400, "Debe subir al menos un archivo de metrados")
    if len(archivos) > MAX_ARCHIVOS:
        raise _error(400, f"Se permiten como máximo {MAX_ARCHIVOS} archivos")
    entradas = []
    for archivo in archivos:
        nombre = normalizar_texto(archivo.filename or "")
        if Path(nombre).suffix.lower() not in (".xlsx", ".pdf"):
            raise _error(400, f"El archivo {nombre} no es válido: solo se permiten .xlsx y .pdf")
        contenido = _leer_acotado(archivo, nombre)
        entradas.append(ArchivoEntrada(nombre, contenido))
    return entradas


def _leer_precios(precios: UploadFile | None) -> ArchivoEntrada:
    """Sin lista de precios propia se usa la de ejemplo."""
    if precios is None or not precios.filename:
        return precios_ejemplo()
    nombre = normalizar_texto(precios.filename)
    if Path(nombre).suffix.lower() != ".xlsx":
        raise _error(400, f"La lista de precios {nombre} no es válida: solo .xlsx")
    return ArchivoEntrada(nombre, _leer_acotado(precios, nombre))


def _procesar_y_guardar(s: Session, archivos: list[ArchivoEntrada], precios: ArchivoEntrada,
                        nombre: str, comparar_con: int | None,
                        filas_extra: tuple[list[FilaMetrado], list[Observacion]] | None = None,
                        nombres_extra: list[str] | None = None) -> dict:
    anterior = None
    if comparar_con is not None:
        previo = _version_o_404(s, comparar_con)  # antes de procesar: si falla, no se guarda nada
        anterior = (previo.nombre, previo.partidas)
    resultado = procesar(archivos, precios, nombre, anterior=anterior,
                         filas_extra=filas_extra, nombres_extra=nombres_extra)
    version_id = guardar_resultado(s, resultado, comparado_con=comparar_con)
    podar(s)
    return resultado_a_json(resultado, version_id)


def crear_app(database_url: str | None = None) -> FastAPI:
    @asynccontextmanager
    async def ciclo_de_vida(app: FastAPI):
        motor = crear_motor(database_url)
        app.state.SessionLocal = sesion(motor)
        with app.state.SessionLocal() as s:
            sembrar(s)
        yield
        motor.dispose()

    app = FastAPI(title="API Procesador de Metrados", description=DESCRIPCION,
                  version="1.0.0", lifespan=ciclo_de_vida)

    @app.exception_handler(HTTPException)
    async def _http(_: Request, exc: HTTPException) -> JSONResponse:
        detalle = str(exc.detail)
        if not isinstance(exc, ErrorEntrada):  # mensajes en inglés de Starlette
            if exc.status_code == 413 or "Too many" in detalle or "exceeded" in detalle:
                detalle = "Archivo o formulario demasiado grande"
            elif exc.status_code == 404:
                detalle = "Recurso no encontrado"
            elif exc.status_code == 405:
                detalle = "Método no permitido"
            elif exc.status_code == 400:
                detalle = "Formulario inválido"
        return JSONResponse({"detalle": detalle}, status_code=exc.status_code)

    @app.exception_handler(Exception)
    async def _interno(_: Request, exc: Exception) -> JSONResponse:
        return _respuesta_error_interno(exc)

    @app.exception_handler(RequestValidationError)
    async def _validacion(_: Request, exc: RequestValidationError) -> JSONResponse:
        campos = "; ".join(
            f"{'.'.join(str(x) for x in e['loc'][1:]) or e['loc'][0]}: {e['msg']}"
            for e in exc.errors())
        return JSONResponse({"detalle": f"Datos de entrada inválidos: {campos}"}, status_code=422)

    # El manejador de `Exception` responde por fuera de CORS; atrapar aquí el error hace que
    # el 500 lleve la cabecera y el navegador pueda mostrar el mensaje.
    @app.middleware("http")
    async def _errores_con_cors(request: Request, siguiente):
        try:
            return await siguiente(request)
        except Exception as exc:
            return _respuesta_error_interno(exc)

    # Se agrega al final para quedar por fuera de los demás middlewares.
    app.add_middleware(CORSMiddleware, allow_origins=_origenes_cors(), allow_methods=["*"],
                       allow_headers=["*"], expose_headers=["Content-Disposition"])

    @app.get("/salud", summary="Estado del servicio",
             description="Indica que el servicio está vivo. Sirve también para despertar el servidor.")
    def salud() -> dict:
        return {"estado": "ok"}

    @app.post("/procesar", summary="Procesar archivos de metrados",
              description="Lee los archivos subidos (1 a 10, .xlsx o .pdf, máximo 5 MB cada uno), "
                          "los consolida y presupuesta con la lista de precios (si no se envía, "
                          "se usa la de ejemplo). Guarda la versión en el historial y devuelve "
                          "resumen, presupuesto, observaciones y comparación. Con `comparar_con` "
                          "(id de una versión anterior) compara contra esa versión.")
    def procesar_archivos(
        archivos: list[UploadFile] = File(default=[], description="Metrados .xlsx o .pdf (1 a 10)"),
        precios: UploadFile | None = File(default=None, description="Lista de precios .xlsx (opcional)"),
        nombre: str = Form(default="", description="Nombre de la versión"),
        comparar_con: int | None = Form(default=None, description="Id de la versión a comparar (opcional)"),
        s: Session = Depends(_sesion),
    ) -> dict:
        nombre = _limpiar_nombre(nombre)
        if not nombre:
            raise _error(400, "El nombre de la versión es obligatorio")
        entradas = _leer_subidas(archivos)
        lista_precios = _leer_precios(precios)
        return _procesar_y_guardar(s, entradas, lista_precios, nombre, comparar_con)

    @app.post("/procesar-ejemplo", summary="Procesar los archivos de ejemplo",
              description="Procesa los archivos de ejemplo de la revisión B del servidor y los "
                          "compara contra la revisión A sembrada, para mostrar una comparación. "
                          "Guarda la versión en el historial.")
    def procesar_ejemplo(
        nombre: str = Form(default=NOMBRE_EJEMPLO, description="Nombre de la versión"),
        s: Session = Depends(_sesion),
    ) -> dict:
        nombre = _limpiar_nombre(nombre) or NOMBRE_EJEMPLO
        id_a = s.scalar(select(VersionDB.id).where(
            VersionDB.es_ejemplo.is_(True), VersionDB.nombre == NOMBRE_A))
        return _procesar_y_guardar(s, archivos_ejemplo("B"), precios_ejemplo(), nombre, id_a)

    @app.get("/versiones", summary="Listar el historial",
             description="Lista las versiones guardadas, de la más reciente a la más antigua.")
    def versiones(s: Session = Depends(_sesion)) -> list[dict]:
        return listar_versiones(s)

    @app.get("/versiones/{version_id}", summary="Detalle de una versión",
             description="Devuelve en JSON el resumen, presupuesto, observaciones y comparación "
                         "de una versión del historial.")
    def detalle(version_id: IdVersion, s: Session = Depends(_sesion)) -> dict:
        return resultado_a_json(_version_o_404(s, version_id), version_id)

    @app.delete("/versiones/{version_id}", status_code=204, summary="Borrar una versión",
                description="Borra una versión del historial. Las versiones de ejemplo no se borran.")
    def borrar(version_id: IdVersion, s: Session = Depends(_sesion)) -> Response:
        v = s.get(VersionDB, version_id)
        if v is None:
            raise _error(404, f"No existe la versión {version_id}")
        if v.es_ejemplo:
            raise _error(400, "Las versiones de ejemplo no se pueden borrar")
        borrar_version(s, version_id)
        return Response(status_code=204)

    @app.get("/versiones/{version_id}/excel", summary="Descargar el Excel de una versión",
             description="Regenera y descarga el libro Excel (con formato y gráficos) de la versión.",
             response_class=Response, responses={200: {"content": {TIPO_XLSX: {}}}})
    def descargar_excel(version_id: IdVersion, s: Session = Depends(_sesion)) -> Response:
        return _respuesta_excel(_version_o_404(s, version_id))

    @app.get("/comparar", summary="Comparar dos versiones",
             description="Compara la versión `nueva` contra la `anterior`. Devuelve JSON, o el "
                         "Excel de la versión nueva con la hoja Comparación si `formato=xlsx`.",
             response_class=Response, responses={200: {"content": {TIPO_XLSX: {}}}})
    def comparar_versiones(anterior: IdConsulta, nueva: IdConsulta, formato: str = "json",
                           s: Session = Depends(_sesion)) -> Response:
        if formato not in ("json", "xlsx"):
            raise _error(400, "El formato debe ser json o xlsx")
        previo = _version_o_404(s, anterior)
        actual = _version_o_404(s, nueva)
        comparacion = comparar(previo.partidas, actual.partidas, previo.nombre)
        if formato == "xlsx":
            return _respuesta_excel(replace(actual, comparacion=comparacion))
        return JSONResponse(comparacion_a_json(comparacion))

    app.include_router(crear_router(sys.modules[__name__]))
    return app


app = crear_app(os.environ.get("DATABASE_URL"))
