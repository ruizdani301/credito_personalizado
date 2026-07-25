"""Orquestador de enriquecimiento — Combina ADRES + INFOFINDER_PRO.

Este módulo coordina las consultas a ambas fuentes externas,
registra la trazabilidad en audit_logs y retorna un resultado consolidado.
"""
from __future__ import annotations

import asyncio
import logging
import time
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.adres_scraper import consultar_adres
from app.infrastructure.infofinder_adapter import consultar_infofinder
from app.infrastructure.repositories import AuditRepository, EnriquecimientoRepository
from app.domain.models import EnriquecimientoResultado

logger = logging.getLogger(__name__)


async def enriquecer_cedula(
    cedula: str,
    email: Optional[str] = None,
    telefono: Optional[str] = None,
    username: Optional[str] = None,
    session: AsyncSession = None,
) -> dict:
    """Orquesta el enriquecimiento completo de una cédula.

    Ejecuta en paralelo:
    1. ADRES (Selenium) → datos de EPS y afiliación
    2. INFOFINDER_PRO → redes sociales, email, teléfono

    Registra cada paso en audit_logs para trazabilidad (HU-06).
    """
    t0 = time.monotonic()
    audit = AuditRepository(session) if session else None

    # Registrar inicio
    if audit:
        await audit.registrar(
            cedula=cedula,
            fuente="ORQUESTADOR",
            tipo_evento="ENRIQUECIMIENTO",
            mensaje="Iniciando enriquecimiento paralelo ADRES + INFOFINDER",
            request_payload={"cedula": cedula, "email": email, "telefono": telefono},
        )

    # ── Ejecutar ambas fuentes en paralelo ──
    logger.info(f"[ORQUESTADOR] Iniciando enriquecimiento para cédula {cedula}")

    task_adres = asyncio.create_task(_ejecutar_adres(cedula))
    task_infofinder = asyncio.create_task(
        _ejecutar_infofinder(cedula, email, telefono, username)
    )

    resultados_adres, resultados_infofinder = await asyncio.gather(
        task_adres, task_infofinder, return_exceptions=True
    )

    # Manejar excepciones
    if isinstance(resultados_adres, Exception):
        logger.error(f"[ORQUESTADOR] Error en ADRES: {resultados_adres}")
        resultados_adres = {"error": str(resultados_adres), "fuente": "ADRES"}

    if isinstance(resultados_infofinder, Exception):
        logger.error(f"[ORQUESTADOR] Error en INFOFINDER: {resultados_infofinder}")
        resultados_infofinder = {"error": str(resultados_infofinder), "fuente": "INFOFINDER_PRO"}

    duracion_total = int((time.monotonic() - t0) * 1000)

    # ── Guardar resultado consolidado ──
    resultado_consolidado = {
        "cedula": cedula,
        "datos_adres": resultados_adres,
        "datos_infofinder": resultados_infofinder,
        "fuentes_consultadas": ["ADRES", "INFOFINDER_PRO"],
        "duracion_total_ms": duracion_total,
    }

    # Guardar en BD si hay sesión (una sola operación de sesión)
    if session:
        enrich_repo = EnriquecimientoRepository(session)
        resultado_db = EnriquecimientoResultado(
            cedula=cedula,
            datos_adres=resultados_adres if not isinstance(resultados_adres, Exception) else None,
            datos_infofinder=resultados_infofinder if not isinstance(resultados_infofinder, Exception) else None,
        )
        await enrich_repo.guardar(resultado_db)

        # Registrar finalización con nueva sesión para evitar conflictos
        from app.database import async_session_factory
        async with async_session_factory() as audit_session:
            audit_repo = AuditRepository(audit_session)
            await audit_repo.registrar(
                cedula=cedula,
                fuente="ORQUESTADOR",
                tipo_evento="ENRIQUECIMIENTO",
                mensaje=f"Enriquecimiento completado en {duracion_total}ms",
                response_payload={"fuentes": ["ADRES", "INFOFINDER_PRO"]},
                duracion_ms=duracion_total,
            )
            await audit_repo.registrar(
                cedula=cedula,
                fuente="ADRES",
                tipo_evento="RESPONSE",
                estado="OK" if not resultados_adres.get("error") else "ERROR",
                response_payload=resultados_adres,
                duracion_ms=duracion_total,
            )
            await audit_repo.registrar(
                cedula=cedula,
                fuente="INFOFINDER",
                tipo_evento="RESPONSE",
                estado="OK" if not resultados_infofinder.get("error") else "ERROR",
                response_payload=resultados_infofinder,
                duracion_ms=duracion_total,
            )

    logger.info(f"[ORQUESTADOR] Enriquecimiento completado para {cedula} en {duracion_total}ms")
    return resultado_consolidado


async def _ejecutar_adres(cedula: str) -> dict:
    """Ejecuta la consulta ADRES con trazabilidad."""
    resultado = await consultar_adres(cedula)
    return resultado or {"error": "Sin resultados de ADRES", "fuente": "ADRES"}


async def _ejecutar_infofinder(
    cedula: str,
    email: Optional[str],
    telefono: Optional[str],
    username: Optional[str],
) -> dict:
    """Ejecuta la consulta INFOFINDER_PRO con trazabilidad."""
    resultado = await consultar_infofinder(email=email, telefono=telefono, username=username)
    return resultado
