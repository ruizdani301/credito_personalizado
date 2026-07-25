"""Modelos ORM del dominio Colsubsidio — SQLAlchemy 2.x async."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, ForeignKey, Index, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import engine
from app.domain.enums import CategoriaAfiliacion


# ───────────────────────────── Base ──────────────────────────────
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


# ───────────────────── Categorías de Referencia ──────────────────
class CategoriaAfiliacionRef(Base):
    """Catálogo de categorías de afiliación (A, B, C, D)."""

    __tablename__ = "categorias_afiliacion_ref"

    id: Mapped[int] = mapped_column(primary_key=True)
    codigo: Mapped[str] = mapped_column(String(5), unique=True, nullable=False)
    nombre: Mapped[str] = mapped_column(String(100), nullable=False)
    descripcion: Mapped[str | None] = mapped_column(Text)
    rango_salario_min: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    rango_salario_max: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    porcentaje_endeudamiento_max: Mapped[Decimal] = mapped_column(Numeric(5, 2))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    afiliados: Mapped[list["Afiliado"]] = relationship(back_populates="categoria")

    def __repr__(self) -> str:
        return f"<Categoria {self.codigo} – {self.nombre}>"


# ───────────────────── Afiliados Sintéticos ──────────────────────
class Afiliado(Base):
    """Afiliado sintético con datos internos de Colsubsidio."""

    __tablename__ = "afiliados_sinteticos"
    __table_args__ = (Index("idx_cedula", "numero_identificacion"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    tipo_identificacion: Mapped[str] = mapped_column(String(5), default="CC")
    numero_identificacion: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    nombres: Mapped[str] = mapped_column(String(100), nullable=False)
    apellidos: Mapped[str] = mapped_column(String(100), nullable=False)
    fecha_nacimiento: Mapped[date | None] = mapped_column(Date)
    departamento: Mapped[str | None] = mapped_column(String(50))
    municipio: Mapped[str | None] = mapped_column(String(50))
    email: Mapped[str | None] = mapped_column(String(150))
    telefono: Mapped[str | None] = mapped_column(String(20))
    salario_base: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    categoria_afiliacion_id: Mapped[int] = mapped_column(ForeignKey("categorias_afiliacion_ref.id"))
    estado_afiliado: Mapped[str] = mapped_column(String(30), default="ACTIVO")
    regimen_eps: Mapped[str] = mapped_column(String(20), default="CONTRIBUTIVO")
    entidad_eps: Mapped[str | None] = mapped_column(String(100))
    fecha_afiliacion_efectiva: Mapped[date | None] = mapped_column(Date)
    fecha_finalizacion_afiliacion: Mapped[date | None] = mapped_column(Date)
    tipo_afiliado: Mapped[str] = mapped_column(String(30), default="COTIZANTE")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    categoria: Mapped["CategoriaAfiliacionRef"] = relationship(back_populates="afiliados")

    def __repr__(self) -> str:
        return f"<Afiliado {self.numero_identificacion} – {self.nombres} {self.apellidos}>"


# ───────────────────── Audit Logs (Trazabilidad) ─────────────────
class AuditLog(Base):
    """Registro de trazabilidad para todas las consultas y enriquecimientos (HU-06)."""

    __tablename__ = "audit_logs"
    __table_args__ = (
        Index("idx_cedula_logs", "cedula"),
        Index("idx_fuente", "fuente"),
        Index("idx_created", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    cedula: Mapped[str] = mapped_column(String(20), nullable=False)
    fuente: Mapped[str] = mapped_column(String(50), nullable=False)
    tipo_evento: Mapped[str] = mapped_column(String(50), nullable=False)
    estado: Mapped[str] = mapped_column(String(20), default="OK")
    request_payload: Mapped[dict | None] = mapped_column(JSONB)
    response_payload: Mapped[dict | None] = mapped_column(JSONB)
    mensaje: Mapped[str | None] = mapped_column(Text)
    duracion_ms: Mapped[int | None] = mapped_column()
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self) -> str:
        return f"<AuditLog {self.fuente}/{self.tipo_evento} cédula={self.cedula}>"


# ───────────────────── Enriquecimiento ───────────────────────────
class EnriquecimientoResultado(Base):
    """Resultado del cruce de datos exógenos + internos."""

    __tablename__ = "enriquecimiento_resultados"

    id: Mapped[int] = mapped_column(primary_key=True)
    cedula: Mapped[str] = mapped_column(String(20), index=True, nullable=False)
    datos_adres: Mapped[dict | None] = mapped_column(JSONB)
    datos_infofinder: Mapped[dict | None] = mapped_column(JSONB)
    score_riesgo: Mapped[int | None] = mapped_column()  # 0-100
    nivel_riesgo: Mapped[str | None] = mapped_column(String(20))  # BAJO, MEDIO, ALTO
    producto_asignado: Mapped[str | None] = mapped_column(String(100))
    capacidad_endeudamiento: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self) -> str:
        return f"<Enriquecimiento {self.cedula} → {self.producto_asignado}>"


async def create_tables() -> None:
    """Crea todas las tablas (solo para desarrollo/prototipo)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
