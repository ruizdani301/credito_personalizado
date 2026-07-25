"""Schemas Pydantic (DTOs) para la API — Colsubsidio.

Separados de los modelos ORM para no exponer la DB directamente.
"""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field


# ───────────────────── Categoría ────────────────────────────────
class CategoriaRef(BaseModel):
    """Referencia a la categoría de afiliación."""

    codigo: str
    nombre: str
    porcentaje_endeudamiento_max: Decimal

    model_config = {"from_attributes": True}


# ───────────────────── Afiliado ──────────────────────────────────
class AfiliadoResponse(BaseModel):
    """Respuesta de datos básicos de afiliación (HU-02)."""

    id: int
    tipo_identificacion: str
    numero_identificacion: str
    nombres: str
    apellidos: str
    fecha_nacimiento: Optional[date] = None
    departamento: Optional[str] = None
    municipio: Optional[str] = None
    email: Optional[str] = None
    telefono: Optional[str] = None
    salario_base: Decimal
    estado_afiliado: str
    regimen_eps: str
    entidad_eps: Optional[str] = None
    fecha_afiliacion_efectiva: Optional[date] = None
    tipo_afiliado: str
    categoria: Optional[CategoriaRef] = None

    model_config = {"from_attributes": True}


# ───────────────────── Datos Exógenos ───────────────────────────
class DeudaExterna(BaseModel):
    """Deuda individual del mercado externo."""

    entidad: str
    monto: Decimal
    estado: str  # VIGENTE, MORA, PAGADA
    tipo: str  # TARJETA, HIPOTECARIO, CONSUMO


class DatosADRES(BaseModel):
    """Datos extraídos de ADRES (ex-FOSIGA)."""

    tipo_identificacion: str = "CC"
    numero_identificacion: str
    nombres: str
    apellidos: str
    fecha_nacimiento: Optional[str] = None
    departamento: Optional[str] = None
    municipio: Optional[str] = None
    estado: Optional[str] = None
    entidad: Optional[str] = None
    regimen: Optional[str] = None
    fecha_afiliacion_efectiva: Optional[str] = None
    fecha_finalizacion: Optional[str] = None
    tipo_afiliado: Optional[str] = None


class DatosInfoFinder(BaseModel):
    """Datos simulados de INFOFINDER_PRO (mock)."""

    correo_electronico: Optional[str] = None
    instagram: Optional[str] = None
    deudas_externas: list[DeudaExterna] = []
    redes_sociales: list[str] = []
    riesgo_externo: str = "BAJO"  # BAJO, MEDIO, ALTO


# ───────────────────── Evaluación (HU-04) ───────────────────────
class EvaluacionCredito(BaseModel):
    """Resultado completo de la evaluación de crédito."""

    cedula: str
    afiliado: AfiliadoResponse
    datos_adres: Optional[DatosADRES] = None
    datos_infofinder: Optional[DatosInfoFinder] = None

    score_riesgo: int = Field(..., ge=0, le=100, description="Score 0-100 (0=sin riesgo)")
    nivel_riesgo: str
    capacidad_endeudamiento: Decimal
    deuda_total_externa: Decimal
    endeudamiento_actual_pct: Decimal

    producto_asignado: str
    monto_maximo_oferta: Decimal
    tasa_interes: Decimal
    plazo_maximo_meses: int
    justificacion: str

    fuentes_consultadas: list[str]
    timestamp: datetime


# ───────────────────── Requests ──────────────────────────────────
class CedulaRequest(BaseModel):
    """Request para consultar por cédula."""

    cedula: str = Field(..., min_length=5, max_length=20, description="Número de cédula")


class EvaluacionRequest(BaseModel):
    """Request para evaluar un crédito."""

    cedula: str = Field(..., min_length=5, max_length=20)
    forzar_producto: Optional[str] = Field(None, description="Forzar un producto específico")
