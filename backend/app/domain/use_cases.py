"""Caso de uso: Consultar afiliado por cédula (HU-02).

Expone los datos básicos de afiliación para iniciar el flujo de validación.
"""
from __future__ import annotations

from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models import Afiliado
from app.infrastructure.repositories import AfiliadoRepository


class ConsultarAfiliado:
    """Consulta los datos internos de un afiliado por su cédula."""

    def __init__(self, session: AsyncSession):
        self.repo = AfiliadoRepository(session)

    async def ejecutar(self, cedula: str) -> Optional[Afiliado]:
        """Busca y retorna el afiliado con su categoría."""
        return await self.repo.buscar_por_cedula(cedula)
