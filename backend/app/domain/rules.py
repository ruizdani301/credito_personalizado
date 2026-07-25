"""Motor de reglas de negocio — Asignación automática de productos de crédito.

Cruza categoría de afiliación + datos exógenos → score de riesgo → producto recomendado.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional


@dataclass
class PerfilRiesgo:
    """Perfil calculado de riesgo para un afiliado."""

    score: int  # 0-100 (0 = sin riesgo, 100 = riesgo máximo)
    nivel: str  # BAJO, MEDIO, ALTO
    capacidad_endeudamiento: Decimal
    deuda_total_externa: Decimal
    endeudamiento_actual_pct: Decimal
    justificacion: list[str] = field(default_factory=list)


@dataclass
class OfertaCredito:
    """Oferta de crédito generada."""

    producto: str
    monto_maximo: Decimal
    tasa_interes: Decimal
    plazo_maximo_meses: int
    justificacion: str


# ─────────────────── Tabla de Decisiones ─────────────────────────
# Producto → (tasa base, plazo máximo, monto máximo por categoría)
PRODUCTOS_PORTAFOLIO = {
    "Cupo Rotativo": {
        "tasa_base": Decimal("1.5"),       # % mensual
        "plazo_max": 36,
        "monto_max_por_categoria": {
            "A": Decimal("20000000"),
            "B": Decimal("10000000"),
            "C": Decimal("5000000"),
            "D": Decimal("2000000"),
        },
    },
    "Crédito Mujer": {
        "tasa_base": Decimal("1.2"),
        "plazo_max": 48,
        "monto_max_por_categoria": {
            "A": Decimal("15000000"),
            "B": Decimal("8000000"),
            "C": Decimal("4000000"),
            "D": Decimal("1500000"),
        },
    },
    "Compra de Cartera": {
        "tasa_base": Decimal("1.0"),
        "plazo_max": 60,
        "monto_max_por_categoria": {
            "A": Decimal("30000000"),
            "B": Decimal("15000000"),
            "C": Decimal("8000000"),
            "D": Decimal("3000000"),
        },
    },
    "Microcrédito": {
        "tasa_base": Decimal("2.0"),
        "plazo_max": 24,
        "monto_max_por_categoria": {
            "A": Decimal("5000000"),
            "B": Decimal("3000000"),
            "C": Decimal("2000000"),
            "D": Decimal("1000000"),
        },
    },
}


def calcular_score_riesgo(
    categoria_codigo: str,
    salario: Decimal,
    estado_afiliado: str,
    regimen_eps: str,
    tiene_deudas_externas: bool = False,
    monto_deuda_externa: Decimal = Decimal("0"),
    riesgo_redes: str = "BAJO",
) -> PerfilRiesgo:
    """Calcula el score de riesgo (0-100) basado en reglas de negocio.

    Reglas:
    - Categoría A empieza con score bajo (buena capacidad)
    - Categoría D empieza con score más alto
    - Deudas externas suman puntos
    - Riesgo en redes sociales suma puntos
    - Estado RETIRADO o SUSPENDIDO penaliza
    - Régimen SUBSIDIADO tiene ajuste menor
    """
    justificacion: list[str] = []

    # Score base por categoría (inverso: mejor categoría = menor score)
    score_base = {"A": 10, "B": 25, "C": 45, "D": 60}.get(categoria_codigo, 50)
    justificacion.append(f"Score base por categoría {categoria_codigo}: {score_base}")

    score = score_base

    # Capacidad de endeudamiento estimada (30% del salario mensual)
    capacidad = (salario * Decimal("0.30")).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    justificacion.append(f"Capacidad de endeudamiento: ${capacidad:,.0f} (30% del salario)")

    # Deudas externas
    deuda_total = monto_deuda_externa
    if tiene_deudas_externas and deuda_total > 0:
        if deuda_total > salario * 6:
            score += 25
            justificacion.append(f"Deuda externa alta (${deuda_total:,.0f} > 6x salario): +25")
        elif deuda_total > salario * 3:
            score += 15
            justificacion.append(f"Deuda externa media (${deuda_total:,.0f} > 3x salario): +15")
        else:
            score += 5
            justificacion.append(f"Deuda externa baja (${deuda_total:,.0f}): +5")
    else:
        justificacion.append("Sin deudas externas: +0")

    # Endeudamiento actual
    if deuda_total > 0 and salario > 0:
        endeudamiento_pct = (deuda_total / (salario * 12) * 100).quantize(Decimal("0.1"))
    else:
        endeudamiento_pct = Decimal("0")

    # Riesgo redes sociales
    if riesgo_redes == "ALTO":
        score += 10
        justificacion.append("Riesgo alto en redes sociales: +10")
    elif riesgo_redes == "MEDIO":
        score += 5
        justificacion.append("Riesgo medio en redes sociales: +5")
    else:
        justificacion.append("Riesgo bajo en redes sociales: +0")

    # Estado de afiliado
    if estado_afiliado in ("RETIRADO", "SUSPENDIDO"):
        score += 15
        justificacion.append(f"Estado {estado_afiliado}: +15")
    else:
        justificacion.append(f"Estado {estado_afiliado}: +0")

    # Régimen EPS
    if regimen_eps == "SUBSIDIADO":
        score += 3
        justificacion.append("Régimen subsidiado: +3")

    # Tope
    score = min(max(score, 0), 100)

    # Nivel
    if score <= 30:
        nivel = "BAJO"
    elif score <= 60:
        nivel = "MEDIO"
    else:
        nivel = "ALTO"

    justificacion.append(f"Score final: {score} → Riesgo {nivel}")

    return PerfilRiesgo(
        score=score,
        nivel=nivel,
        capacidad_endeudamiento=capacidad,
        deuda_total_externa=deuda_total,
        endeudamiento_actual_pct=endeudamiento_pct,
        justificacion=justificacion,
    )


def asignar_producto(
    perfil: PerfilRiesgo,
    categoria_codigo: str,
    salario: Decimal,
    es_mujer: bool = False,
    deuda_externa_entidades: Optional[list[str]] = None,
) -> OfertaCredito:
    """Asigna el producto más adecuado del portafolio basado en el perfil de riesgo.

    Lógica de asignación:
    - Riesgo ALTO → solo Microcrédito (si es categoría D, microcrédito de bajo monto)
    - Riesgo MEDIO → Cupo Rotativo o Compra de Cartera
    - Riesgo BAJO → todos los productos disponibles
    - Crédito Mujer: solo si es mujer y riesgo ≤ MEDIO
    - Compra de Cartera: prioridad si tiene deudas en múltiples entidades
    """
    monto_disponible = perfil.capacidad_endeudamiento * 12  # Hasta 12 meses de capacidad

    # ── Riesgo ALTO ──
    if perfil.nivel == "ALTO":
        producto = PRODUCTOS_PORTAFOLIO["Microcrédito"]
        monto = min(monto_disponible, producto["monto_max_por_categoria"][categoria_codigo])
        return OfertaCredito(
            producto="Microcrédito",
            monto_maximo=monto,
            tasa_interes=producto["tasa_base"],
            plazo_maximo_meses=producto["plazo_max"],
            justificacion="Riesgo alto: se ofrece Microcrédito como opción segura de bajo monto.",
        )

    # ── Deudas en múltiples entidades → Compra de Cartera ──
    if deuda_externa_entidades and len(deuda_externa_entidades) >= 2:
        producto = PRODUCTOS_PORTAFOLIO["Compra de Cartera"]
        monto = min(monto_disponible, producto["monto_max_por_categoria"][categoria_codigo])
        return OfertaCredito(
            producto="Compra de Cartera",
            monto_maximo=monto,
            tasa_interes=producto["tasa_base"],
            plazo_maximo_meses=producto["plazo_max"],
            justificacion=f"Deudas en {len(deuda_externa_entidades)} entidades: Compra de Cartera para consolidar.",
        )

    # ── Crédito Mujer (si aplica) ──
    if es_mujer and perfil.nivel in ("BAJO", "MEDIO"):
        producto = PRODUCTOS_PORTAFOLIO["Crédito Mujer"]
        monto = min(monto_disponible, producto["monto_max_por_categoria"][categoria_codigo])
        return OfertaCredito(
            producto="Crédito Mujer",
            monto_maximo=monto,
            tasa_interes=producto["tasa_base"],
            plazo_maximo_meses=producto["plazo_max"],
            justificacion="Afiliada mujer con riesgo favorable: Crédito Mujer con tasa preferencial.",
        )

    # ── Riesgo MEDIO → Cupo Rotativo ──
    if perfil.nivel == "MEDIO":
        producto = PRODUCTOS_PORTAFOLIO["Cupo Rotativo"]
        monto = min(monto_disponible, producto["monto_max_por_categoria"][categoria_codigo])
        return OfertaCredito(
            producto="Cupo Rotativo",
            monto_maximo=monto,
            tasa_interes=producto["tasa_base"],
            plazo_maximo_meses=producto["plazo_max"],
            justificacion="Riesgo medio: Cupo Rotativo con control de cuota mensual.",
        )

    # ── Riesgo BAJO → Cupo Rotativo (mejor opción) ──
    producto = PRODUCTOS_PORTAFOLIO["Cupo Rotativo"]
    monto = min(monto_disponible, producto["monto_max_por_categoria"][categoria_codigo])
    return OfertaCredito(
        producto="Cupo Rotativo",
        monto_maximo=monto,
        tasa_interes=producto["tasa_base"],
        plazo_maximo_meses=producto["plazo_max"],
        justificacion="Riesgo bajo: Cupo Rotativo con el mejor monto y tasa disponible.",
    )
