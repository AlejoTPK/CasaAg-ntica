"""Rutas para métricas y dashboard del piloto comercial."""

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend_piloto.db import get_db
from backend_piloto.modelos import Cliente, EstadoVenta, Producto, Venta

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/")
async def metricas(db: AsyncSession = Depends(get_db)) -> dict[str, int]:
    """Retorna contadores clave del sistema."""
    total_clientes = await db.scalar(select(func.count()).select_from(Cliente)) or 0
    total_productos = await db.scalar(select(func.count()).select_from(Producto)) or 0
    total_ventas = await db.scalar(select(func.count()).select_from(Venta)) or 0
    ventas_pendientes = (
        await db.scalar(
            select(func.count()).select_from(Venta).where(Venta.estado == EstadoVenta.PENDIENTE)  # type: ignore[arg-type]
        )
        or 0
    )
    return {
        "clientes": total_clientes,
        "productos": total_productos,
        "ventas": total_ventas,
        "ventas_pendientes": ventas_pendientes,
    }
