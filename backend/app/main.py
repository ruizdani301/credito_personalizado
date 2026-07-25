"""Punto de entrada de la API FastAPI — Colsubsidio Hackathon."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.adapters.api.credito_routes import router as credito_router
from app.database import engine
from app.domain.models import Base


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Crea tablas al iniciar y ejecuta seed si la DB está vacía."""
    from sqlalchemy import text

    # 1. Crear tablas (commit automático con engine.begin)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # 2. Seed idempotente (transacción separada)
    async with engine.begin() as conn:
        result = await conn.execute(text("SELECT COUNT(*) FROM categorias_afiliacion_ref"))
        count = result.scalar()
        if count == 0:
            import pathlib
            seed_path = pathlib.Path(__file__).parent.parent / "scripts" / "seed.sql"
            if seed_path.exists():
                seed_sql = seed_path.read_text()
                await conn.exec_driver_sql(seed_sql)

    yield
    await engine.dispose()


app = FastAPI(
    title="Colsubsidio — Motor de Crédito",
    description="API para enriquecimiento de datos y asignación automática de productos de crédito.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Registrar routers
app.include_router(credito_router)


@app.get("/api/health")
async def health_check():
    """Endpoint de salud del servicio."""
    return {"status": "ok", "service": "colsubsidio-credito"}
