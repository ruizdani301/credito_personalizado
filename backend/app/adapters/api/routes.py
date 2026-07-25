"""Router principal de la API REST."""

from fastapi import APIRouter

api_router = APIRouter()


@api_router.get("/portfolio")
async def portfolio():
    """Portafolio de productos de crédito disponibles."""
    return {
        "productos": [
            {"nombre": "Cupo Rotativo", "descripcion": "Línea de crédito rotativa"},
            {"nombre": "Crédito Mujer", "descripcion": "Producto para emprendedoras"},
            {"nombre": "Compra de Cartera", "descripcion": "Transferencia de deuda"},
            {"nombre": "Crédito Educación", "descripcion": "Financiación académica"},
            {"nombre": "Microcrédito", "descripcion": "Crédito de bajo monto"},
        ]
    }
