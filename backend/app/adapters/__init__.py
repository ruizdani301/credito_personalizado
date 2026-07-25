"""Routers de la API — Colsubsidio."""

from fastapi import APIRouter

router = APIRouter(prefix="/api")


@router.get("/creditos/portfolio")
async def portfolio():
    """Portafolio de productos de crédito disponibles."""
    return {
        "productos": [
            {"nombre": "Cupo Rotativo", "descripcion": "Línea de crédito rotativa para necesidades del afiliado"},
            {"nombre": "Crédito Mujer", "descripcion": "Producto diseñado para emprendedoras afiliadas"},
            {"nombre": "Compra de Cartera", "descripcion": "Transferencia de deuda desde otra entidad"},
            {"nombre": "Crédito Educación", "descripcion": "Financiación de programas académicos"},
            {"nombre": "Microcrédito", "descripcion": "Crédito de bajo monto para emprendedores"},
        ]
    }
