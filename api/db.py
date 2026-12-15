"""Historial de versiones en SQLite (local) o Postgres (producción)."""
from __future__ import annotations

import json
from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy import DateTime, Engine, ForeignKey, Text, create_engine, func, select
from sqlalchemy.orm import (DeclarativeBase, Mapped, Session, mapped_column, relationship,
                            sessionmaker)
from sqlalchemy.pool import StaticPool

from procesador.comparacion import comparar
from procesador.modelos import Observacion, PartidaPresupuesto, Resultado
from procesador.registro import FilaRegistro

URL_POR_DEFECTO = "sqlite:///historial.db"
ZONA = ZoneInfo("America/Lima")
MAX_BORRADORES = 30  # borradores de visitantes; los de ejemplo no cuentan


class Base(DeclarativeBase):
    pass


class VersionDB(Base):
    __tablename__ = "versiones"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(Text)
    fecha: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    archivos: Mapped[str] = mapped_column(Text)  # JSON
    costo_total: Mapped[float]
    n_partidas: Mapped[int]
    es_ejemplo: Mapped[bool] = mapped_column(default=False)
    comparado_con: Mapped[int | None]

    partidas: Mapped[list[PartidaDB]] = relationship(
        back_populates="version", cascade="all, delete-orphan", order_by="PartidaDB.id")
    observaciones: Mapped[list[ObservacionDB]] = relationship(
        back_populates="version", cascade="all, delete-orphan", order_by="ObservacionDB.id")


class PartidaDB(Base):
    __tablename__ = "partidas"

    id: Mapped[int] = mapped_column(primary_key=True)
    version_id: Mapped[int] = mapped_column(ForeignKey("versiones.id"), index=True)
    especialidad: Mapped[str] = mapped_column(Text)
    codigo: Mapped[str] = mapped_column(Text)
    descripcion: Mapped[str] = mapped_column(Text)
    unidad: Mapped[str] = mapped_column(Text)
    cantidad: Mapped[float]
    precio_unitario: Mapped[float | None]
    parcial: Mapped[float]
    n_filas: Mapped[int]

    version: Mapped[VersionDB] = relationship(back_populates="partidas")


class ObservacionDB(Base):
    __tablename__ = "observaciones"

    id: Mapped[int] = mapped_column(primary_key=True)
    version_id: Mapped[int] = mapped_column(ForeignKey("versiones.id"), index=True)
    archivo: Mapped[str] = mapped_column(Text)
    ubicacion: Mapped[str] = mapped_column(Text)
    fila: Mapped[int | None]
    codigo: Mapped[str | None] = mapped_column(Text)
    nivel: Mapped[str] = mapped_column(Text)
    mensaje: Mapped[str] = mapped_column(Text)

    version: Mapped[VersionDB] = relationship(back_populates="observaciones")


class BorradorDB(Base):
    __tablename__ = "borradores"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(Text)
    creado: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    modificado: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    es_ejemplo: Mapped[bool] = mapped_column(default=False)

    filas: Mapped[list[FilaRegistroDB]] = relationship(
        back_populates="borrador", cascade="all, delete-orphan", order_by="FilaRegistroDB.id")


class FilaRegistroDB(Base):
    __tablename__ = "filas_registro"

    id: Mapped[int] = mapped_column(primary_key=True)
    borrador_id: Mapped[int] = mapped_column(ForeignKey("borradores.id"), index=True)
    codigo: Mapped[str] = mapped_column(Text)
    elemento: Mapped[str] = mapped_column(Text)
    veces: Mapped[float]
    largo: Mapped[float | None]
    ancho: Mapped[float | None]
    alto: Mapped[float | None]
    cantidad: Mapped[float | None]

    borrador: Mapped[BorradorDB] = relationship(back_populates="filas")


def normalizar_url(url: str | None) -> str:
    if not url:
        return URL_POR_DEFECTO
    for prefijo in ("postgres://", "postgresql://"):
        if url.startswith(prefijo):
            return "postgresql+psycopg://" + url[len(prefijo):]
    return url


def crear_motor(url: str | None) -> Engine:
    url = normalizar_url(url)
    opciones: dict = {}
    if url.startswith("sqlite"):
        opciones["connect_args"] = {"check_same_thread": False}
        if url in ("sqlite://", "sqlite:///:memory:"):
            opciones["poolclass"] = StaticPool
    else:
        opciones["pool_pre_ping"] = True
    motor = create_engine(url, **opciones)
    Base.metadata.create_all(motor)
    return motor


def sesion(motor: Engine) -> sessionmaker[Session]:
    """Fábrica de sesiones: `with sesion(motor)() as s: ...`."""
    return sessionmaker(motor, expire_on_commit=False)


def guardar_resultado(s: Session, r: Resultado, es_ejemplo: bool = False,
                      comparado_con: int | None = None) -> int:
    version = VersionDB(
        nombre=r.nombre, fecha=_con_zona(r.fecha), archivos=json.dumps(r.archivos, ensure_ascii=False),
        costo_total=r.costo_total, n_partidas=r.n_partidas,
        es_ejemplo=es_ejemplo, comparado_con=comparado_con,
        partidas=[PartidaDB(**vars(p)) for p in r.partidas],
        observaciones=[ObservacionDB(**vars(o)) for o in r.observaciones],
    )
    s.add(version)
    s.commit()
    return version.id


def listar_versiones(s: Session) -> list[dict]:
    versiones = s.scalars(select(VersionDB).order_by(VersionDB.fecha.desc(), VersionDB.id.desc()))
    return [
        {"id": v.id, "nombre": v.nombre, "fecha": _con_zona(v.fecha).isoformat(),
         "n_partidas": v.n_partidas, "costo_total": v.costo_total, "es_ejemplo": v.es_ejemplo}
        for v in versiones
    ]


def _con_zona(fecha: datetime) -> datetime:
    # SQLite no guarda la zona horaria
    return fecha.astimezone(ZONA) if fecha.tzinfo else fecha.replace(tzinfo=ZONA)


def _partidas(v: VersionDB) -> list[PartidaPresupuesto]:
    return [PartidaPresupuesto(p.especialidad, p.codigo, p.descripcion, p.unidad, p.cantidad,
                               p.precio_unitario, p.parcial, p.n_filas) for p in v.partidas]


def cargar_resultado(s: Session, version_id: int) -> Resultado | None:
    v = s.get(VersionDB, version_id)
    if v is None:
        return None
    partidas = _partidas(v)
    comparacion = None
    anterior = s.get(VersionDB, v.comparado_con) if v.comparado_con is not None else None
    if anterior is not None:
        comparacion = comparar(_partidas(anterior), partidas, anterior.nombre)
    return Resultado(
        nombre=v.nombre, fecha=_con_zona(v.fecha), archivos=json.loads(v.archivos),
        partidas=partidas,
        observaciones=[Observacion(o.archivo, o.ubicacion, o.fila, o.codigo, o.nivel, o.mensaje)
                       for o in v.observaciones],
        comparacion=comparacion,
    )


def borrar_version(s: Session, version_id: int) -> bool:
    """Borra una versión; las que se comparaban con ella quedan sin comparación."""
    version = s.get(VersionDB, version_id)
    if version is None:
        return False
    for v in s.scalars(select(VersionDB).where(VersionDB.comparado_con == version_id)):
        v.comparado_con = None
    s.delete(version)  # el cascade del ORM borra partidas y observaciones
    s.commit()
    return True


def podar(s: Session, maximo: int = 50) -> int:
    """Borra las versiones de visitantes más antiguas que pasen el máximo."""
    ids = list(s.scalars(select(VersionDB.id).where(VersionDB.es_ejemplo.is_(False))
                         .order_by(VersionDB.fecha.desc(), VersionDB.id.desc())))
    sobrantes = ids[maximo:]
    for version in s.scalars(select(VersionDB).where(VersionDB.id.in_(sobrantes))):
        s.delete(version)  # el cascade del ORM borra partidas y observaciones
    s.commit()
    return len(sobrantes)


# ---------------------------------------------------------------- borradores del registro manual

def _ahora() -> datetime:
    return datetime.now(ZONA)


def crear_borrador(s: Session, nombre: str, es_ejemplo: bool = False) -> int:
    ahora = _ahora()
    borrador = BorradorDB(nombre=nombre, creado=ahora, modificado=ahora, es_ejemplo=es_ejemplo)
    s.add(borrador)
    s.commit()
    return borrador.id


def listar_borradores(s: Session) -> list[dict]:
    n_filas = (select(func.count(FilaRegistroDB.id))
               .where(FilaRegistroDB.borrador_id == BorradorDB.id).scalar_subquery())
    borradores = s.execute(select(BorradorDB, n_filas).order_by(BorradorDB.modificado.desc(),
                                                                BorradorDB.id.desc()))
    return [
        {"id": b.id, "nombre": b.nombre, "n_filas": n,
         "modificado": _con_zona(b.modificado).isoformat(), "es_ejemplo": b.es_ejemplo}
        for b, n in borradores
    ]


def obtener_borrador(s: Session, borrador_id: int) -> BorradorDB | None:
    return s.get(BorradorDB, borrador_id)


def _datos_fila(fila: FilaRegistro) -> dict:
    return {"codigo": fila.codigo, "elemento": fila.elemento, "veces": fila.veces,
            "largo": fila.largo, "ancho": fila.ancho, "alto": fila.alto,
            "cantidad": fila.cantidad}


def agregar_fila(s: Session, borrador_id: int, fila: FilaRegistro) -> int:
    nueva = FilaRegistroDB(borrador_id=borrador_id, **_datos_fila(fila))
    s.add(nueva)
    s.get(BorradorDB, borrador_id).modificado = _ahora()
    s.commit()
    return nueva.id


def _fila_de(s: Session, borrador_id: int, fila_id: int) -> FilaRegistroDB | None:
    fila = s.get(FilaRegistroDB, fila_id)
    return fila if fila is not None and fila.borrador_id == borrador_id else None


def editar_fila(s: Session, borrador_id: int, fila_id: int, fila: FilaRegistro) -> bool:
    actual = _fila_de(s, borrador_id, fila_id)
    if actual is None:
        return False
    for campo, valor in _datos_fila(fila).items():
        setattr(actual, campo, valor)
    s.get(BorradorDB, borrador_id).modificado = _ahora()
    s.commit()
    return True


def borrar_fila(s: Session, borrador_id: int, fila_id: int) -> bool:
    actual = _fila_de(s, borrador_id, fila_id)
    if actual is None:
        return False
    s.delete(actual)
    s.get(BorradorDB, borrador_id).modificado = _ahora()
    s.commit()
    return True


def borrar_borrador(s: Session, borrador_id: int) -> bool:
    borrador = s.get(BorradorDB, borrador_id)
    if borrador is None:
        return False
    s.delete(borrador)  # el cascade del ORM borra sus filas
    s.commit()
    return True


def podar_borradores(s: Session, maximo: int | None = None) -> int:
    """Borra los borradores de visitantes más antiguos que pasen el máximo."""
    maximo = MAX_BORRADORES if maximo is None else maximo
    ids = list(s.scalars(select(BorradorDB.id).where(BorradorDB.es_ejemplo.is_(False))
                         .order_by(BorradorDB.modificado.desc(), BorradorDB.id.desc())))
    sobrantes = ids[maximo:]
    for borrador in s.scalars(select(BorradorDB).where(BorradorDB.id.in_(sobrantes))):
        s.delete(borrador)
    s.commit()
    return len(sobrantes)


def filas_de(b: BorradorDB) -> list[FilaRegistro]:
    return [FilaRegistro(f.codigo, f.elemento, f.veces, f.largo, f.ancho, f.alto, f.cantidad)
            for f in b.filas]
