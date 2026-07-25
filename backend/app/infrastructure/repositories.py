"""Repositorios de acceso a datos — Capa de infraestructura.

Implementa los repositorios contra PostgreSQL usando SQLAlchemy async.
"""
from __future__ import annotations

from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.domain.models import Afiliado, AuditLog, CategoriaAfiliacionRef, EnriquecimientoResultado


class AfiliadoRepository:
    """Acceso a datos de afiliados."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def buscar_por_cedula(self, cedula: str) -> Optional[Afiliado]:
        """Busca un afiliado por número de cédula."""
        stmt = (
            select(Afiliado)
            .options(selectinload(Afiliado.categoria))
            .where(Afiliado.numero_identificacion == cedula)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def listar_todos(self, limit: int = 100, offset: int = 0) -> list[Afiliado]:
        """Lista todos los afiliados con paginación."""
        stmt = (
            select(Afiliado)
            .options(selectinload(Afiliado.categoria))
            .offset(offset)
            .limit(limit)
            .order_by(Afiliado.id)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())


class AuditRepository:
    """Repositorio de trazabilidad (logs de auditoría)."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def registrar(
        self,
        cedula: str,
        fuente: str,
        tipo_evento: str,
        estado: str = "OK",
        request_payload: dict | None = None,
        response_payload: dict | None = None,
        mensaje: str | None = None,
        duracion_ms: int | None = None,
    ) -> AuditLog:
        """Registra un evento de auditoría."""
        log = AuditLog(
            cedula=cedula,
            fuente=fuente,
            tipo_evento=tipo_evento,
            estado=estado,
            request_payload=request_payload,
            response_payload=response_payload,
            mensaje=mensaje,
            duracion_ms=duracion_ms,
        )
        try:
            self.session.add(log)
            await self.session.flush()
        except Exception as e:
            # If flush fails (e.g., during another flush), create a new session
            from app.database import async_session_factory
            async with async_session_factory() as new_session:
                new_session.add(log)
                await new_session.commit()
        return log

    async def obtener_por_cedula(self, cedula: str, limit: int = 50) -> list[AuditLog]:
        """Obtiene todos los logs de auditoría para una cédula."""
        stmt = (
            select(AuditLog)
            .where(AuditLog.cedula == cedula)
            .order_by(AuditLog.created_at.desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())


class EnriquecimientoRepository:
    """Repositorio de resultados de enriquecimiento."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def guardar(self, resultado: EnriquecimientoResultado) -> EnriquecimientoResultado:
        """Guarda o actualiza un resultado de enriquecimiento."""
        self.session.add(resultado)
        await self.session.flush()
        return resultado

    async def obtener_por_cedula(self, cedula: str) -> Optional[EnriquecimientoResultado]:
        """Obtiene el último enriquecimiento de una cédula."""
        stmt = (
            select(EnriquecimientoResultado)
            .where(EnriquecimientoResultado.cedula == cedula)
            .order_by(EnriquecimientoResultado.created_at.desc())
            .limit(1)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
