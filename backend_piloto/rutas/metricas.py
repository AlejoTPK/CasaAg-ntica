"""Rutas de telemetría para consultar métricas de ejecución de agentes."""

from collections.abc import Sequence

from fastapi import APIRouter, Depends
from sqlalchemy import desc, select

from sqlalchemy.ext.asyncio import AsyncSession

from backend_piloto.db import get_db
from backend_piloto.modelos import MetricaEjecucion

router = APIRouter(prefix="/api/metricas", tags=["metricas"])


@router.get("/")
async def listar_metricas(
    etapa: str | None = None,
    agente: str | None = None,
    limite: int = 100,
    db: AsyncSession = Depends(get_db),
) -> Sequence[MetricaEjecucion]:
    """Retorna métricas de ejecución, opcionalmente filtradas."""
    stmt = select(MetricaEjecucion).order_by(desc(MetricaEjecucion.tiempo)).limit(limite)  # type: ignore[arg-type]
    if etapa:
        stmt = stmt.where(MetricaEjecucion.etapa == etapa)  # type: ignore[arg-type]
    if agente:
        stmt = stmt.where(MetricaEjecucion.agente == agente)  # type: ignore[arg-type]
    result = await db.execute(stmt)
    return result.scalars().all()
