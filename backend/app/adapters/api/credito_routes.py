"""Endpoints de la API — Colsubsidio Motor de Crédito.

HU-02: Consulta individual por cédula
HU-03: Enriquecimiento exógeno (ADRES + INFOFINDER)
HU-04: Evaluación y asignación de crédito
HU-06: Trazabilidad de auditoría
"""
from __future__ import annotations

import time
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.domain.models import Afiliado, EnriquecimientoResultado
from app.domain.rules import asignar_producto, calcular_score_riesgo
from app.infrastructure.orchestrator import enriquecer_cedula
from app.infrastructure.repositories import (
    AfiliadoRepository,
    AuditRepository,
    EnriquecimientoRepository,
)

router = APIRouter(prefix="/api", tags=["Crédito"])


# ───────────────── HU-02: Consulta por cédula ──────────────────
@router.get("/afiliados/{cedula}")
async def consultar_afiliado(cedula: str, db: AsyncSession = Depends(get_db)):
    """Consulta los datos básicos de afiliación por cédula.

    Retorna la información del afiliado, su categoría y datos de EPS.
    """
    repo = AfiliadoRepository(db)
    audit = AuditRepository(db)

    t0 = time.monotonic()
    await audit.registrar(
        cedula=cedula,
        fuente="BD_INTERNA",
        tipo_evento="QUERY",
        mensaje=f"Consulta afiliado cédula {cedula}",
    )

    afiliado = await repo.buscar_por_cedula(cedula)

    duracion = int((time.monotonic() - t0) * 1000)
    if afiliado is None:
        await audit.registrar(
            cedula=cedula,
            fuente="BD_INTERNA",
            tipo_evento="RESPONSE",
            estado="ERROR",
            mensaje="Afiliado no encontrado",
            duracion_ms=duracion,
        )
        raise HTTPException(status_code=404, detail=f"No se encontró afiliado con cédula {cedula}")

    await audit.registrar(
        cedula=cedula,
        fuente="BD_INTERNA",
        tipo_evento="RESPONSE",
        mensaje=f"Afiliado encontrado: {afiliado.nombres} {afiliado.apellidos}",
        duracion_ms=duracion,
    )

    return {
        "id": afiliado.id,
        "tipo_identificacion": afiliado.tipo_identificacion,
        "numero_identificacion": afiliado.numero_identificacion,
        "nombres": afiliado.nombres,
        "apellidos": afiliado.apellidos,
        "fecha_nacimiento": afiliado.fecha_nacimiento,
        "departamento": afiliado.departamento,
        "municipio": afiliado.municipio,
        "email": afiliado.email,
        "telefono": afiliado.telefono,
        "salario_base": float(afiliado.salario_base),
        "estado_afiliado": afiliado.estado_afiliado,
        "regimen_eps": afiliado.regimen_eps,
        "entidad_eps": afiliado.entidad_eps,
        "fecha_afiliacion_efectiva": afiliado.fecha_afiliacion_efectiva,
        "tipo_afiliado": afiliado.tipo_afiliado,
        "categoria": {
            "codigo": afiliado.categoria.codigo,
            "nombre": afiliado.categoria.nombre,
            "porcentaje_endeudamiento_max": float(afiliado.categoria.porcentaje_endeudamiento_max),
        },
    }


# ───────────────── HU-04: Evaluar y asignar crédito ────────────
@router.post("/credito/evaluar")
async def evaluar_credito(
    cedula: str,
    forzar_producto: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    """Evalúa la capacidad de endeudamiento y asigna un producto de crédito.

    Cruza datos internos (categoría, salario) con reglas de negocio
    para generar una oferta personalizada.
    """
    afiliado_repo = AfiliadoRepository(db)
    audit_repo = AuditRepository(db)
    enrich_repo = EnriquecimientoRepository(db)

    # 1. Buscar afiliado
    afiliado = await afiliado_repo.buscar_por_cedula(cedula)
    if afiliado is None:
        raise HTTPException(status_code=404, detail=f"Afiliado {cedula} no encontrado")

    t0 = time.monotonic()

    await audit_repo.registrar(
        cedula=cedula,
        fuente="REGLAS_NEGOCIO",
        tipo_evento="QUERY",
        mensaje="Iniciando evaluación de crédito",
    )

    # 2. Intentar recuperar datos exógenos previos (si existen)
    datos_adres = None
    datos_infofinder = None
    enrich_previo = await enrich_repo.obtener_por_cedula(cedula)
    if enrich_previo:
        datos_adres = enrich_previo.datos_adres
        datos_infofinder = enrich_previo.datos_infofinder

    # 3. Calcular score de riesgo
    tiene_deudas = False
    monto_deuda = Decimal("0")
    riesgo_redes = "BAJO"
    entidades_deuda: list[str] = []

    if datos_infofinder:
        deudas = datos_infofinder.get("deudas_externas", [])
        if deudas:
            tiene_deudas = True
            for d in deudas:
                monto_deuda += Decimal(str(d.get("monto", 0)))
                entidades = d.get("entidad", "")
                if entidades not in entidades_deuda:
                    entidades_deuda.append(entidades)
        riesgo_redes = datos_infofinder.get("riesgo_externo", "BAJO")

    perfil = calcular_score_riesgo(
        categoria_codigo=afiliado.categoria.codigo,
        salario=afiliado.salario_base,
        estado_afiliado=afiliado.estado_afiliado,
        regimen_eps=afiliado.regimen_eps,
        tiene_deudas_externas=tiene_deudas,
        monto_deuda_externa=monto_deuda,
        riesgo_redes=riesgo_redes,
    )

    # 4. Asignar producto (o forzar uno)
    if forzar_producto:
        from app.domain.rules import PRODUCTOS_PORTAFOLIO

        if forzar_producto not in PRODUCTOS_PORTAFOLIO:
            raise HTTPException(status_code=400, detail=f"Producto no válido: {forzar_producto}")
        prod = PRODUCTOS_PORTAFOLIO[forzar_producto]
        monto = min(perfil.capacidad_endeudamiento * 12, prod["monto_max_por_categoria"][afiliado.categoria.codigo])
        oferta = {
            "producto": forzar_producto,
            "monto_maximo": float(monto),
            "tasa_interes": float(prod["tasa_base"]),
            "plazo_maximo_meses": prod["plazo_max"],
            "justificacion": f"Forzado por el usuario: {forzar_producto}",
        }
    else:
        es_mujer = "Mujer" in afiliado.nombres or any(
            n in afiliado.nombres.lower() for n in ["maría", "valentina", "laura", "daniela", "natalia"]
        )
        resultado_oferta = asignar_producto(
            perfil=perfil,
            categoria_codigo=afiliado.categoria.codigo,
            salario=afiliado.salario_base,
            es_mujer=es_mujer,
            deuda_externa_entidades=entidades_deuda if entidades_deuda else None,
        )
        oferta = {
            "producto": resultado_oferta.producto,
            "monto_maximo": float(resultado_oferta.monto_maximo),
            "tasa_interes": float(resultado_oferta.tasa_interes),
            "plazo_maximo_meses": resultado_oferta.plazo_maximo_meses,
            "justificacion": resultado_oferta.justificacion,
        }

    # 5. Guardar resultado
    resultado_db = EnriquecimientoResultado(
        cedula=cedula,
        datos_adres=datos_adres,
        datos_infofinder=datos_infofinder,
        score_riesgo=perfil.score,
        nivel_riesgo=perfil.nivel,
        producto_asignado=oferta["producto"],
        capacidad_endeudamiento=perfil.capacidad_endeudamiento,
    )
    await enrich_repo.guardar(resultado_db)

    duracion = int((time.monotonic() - t0) * 1000)
    await audit_repo.registrar(
        cedula=cedula,
        fuente="REGLAS_NEGOCIO",
        tipo_evento="OFERTA",
        mensaje=f"Producto asignado: {oferta['producto']} | Score: {perfil.score} | Riesgo: {perfil.nivel}",
        response_payload=oferta,
        duracion_ms=duracion,
    )

    # 6. Respuesta completa
    return {
        "cedula": cedula,
        "afiliado": {
            "nombres": afiliado.nombres,
            "apellidos": afiliado.apellidos,
            "categoria": afiliado.categoria.codigo,
            "salario": float(afiliado.salario_base),
        },
        "evaluacion": {
            "score_riesgo": perfil.score,
            "nivel_riesgo": perfil.nivel,
            "capacidad_endeudamiento": float(perfil.capacidad_endeudamiento),
            "deuda_total_externa": float(perfil.deuda_total_externa),
            "endeudamiento_actual_pct": float(perfil.endeudamiento_actual_pct),
            "justificacion_reglas": perfil.justificacion,
        },
        "oferta": oferta,
        "fuentes_consultadas": ["BD_INTERNA", "REGLAS_NEGOCIO"] + (
            ["ADRES", "INFOFINDER"] if enrich_previo else []
        ),
        "duracion_ms": duracion,
    }


# ───────────────── HU-03: Enriquecimiento exógeno ─────────────
@router.post("/credito/enriquecer")
async def enriquecer(
    cedula: str,
    email: str | None = None,
    telefono: str | None = None,
    username: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    """Enriquece los datos de un afiliado con fuentes exógenas.

    Ejecuta en paralelo:
    - ADRES (Selenium): datos de EPS y afiliación
    - INFOFINDER_PRO: redes sociales, email, teléfono

    Registra toda la trazabilidad en audit_logs.
    """
    # Verificar que el afiliado existe
    afiliado_repo = AfiliadoRepository(db)
    afiliado = await afiliado_repo.buscar_por_cedula(cedula)
    if afiliado is None:
        raise HTTPException(status_code=404, detail=f"Afiliado {cedula} no encontrado")

    # Enriquecer
    resultado = await enriquecer_cedula(
        cedula=cedula,
        email=email or afiliado.email,
        telefono=telefono or afiliado.telefono,
        username=username,
        session=db,
    )

    return {
        "cedula": cedula,
        "afiliado": {
            "nombres": afiliado.nombres,
            "apellidos": afiliado.apellidos,
            "email": afiliado.email,
        },
        "enriquecimiento": resultado,
    }


# ───────────────── HU-06: Traza de auditoría ──────────────────
@router.get("/audit/{cedula}")
async def obtener_traza(cedula: str, limit: int = 50, db: AsyncSession = Depends(get_db)):
    """Obtiene la traza de auditoría completa para una cédula."""
    repo = AuditRepository(db)
    logs = await repo.obtener_por_cedula(cedula, limit=limit)
    return {
        "cedula": cedula,
        "total": len(logs),
        "trazas": [
            {
                "id": log.id,
                "fuente": log.fuente,
                "tipo_evento": log.tipo_evento,
                "estado": log.estado,
                "mensaje": log.mensaje,
                "duracion_ms": log.duracion_ms,
                "created_at": log.created_at.isoformat() if log.created_at else None,
            }
            for log in logs
        ],
    }


# ───────────────── Listado de afiliados ─────────────────────────
@router.get("/afiliados")
async def listar_afiliados(
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
):
    """Lista todos los afiliados sintéticos."""
    repo = AfiliadoRepository(db)
    afiliados = await repo.listar_todos(limit=limit, offset=offset)
    return {
        "total": len(afiliados),
        "afiliados": [
            {
                "id": a.id,
                "cedula": a.numero_identificacion,
                "nombres": a.nombres,
                "apellidos": a.apellidos,
                "salario": float(a.salario_base),
                "categoria": a.categoria.codigo if a.categoria else None,
                "estado": a.estado_afiliado,
            }
            for a in afiliados
        ],
    }
