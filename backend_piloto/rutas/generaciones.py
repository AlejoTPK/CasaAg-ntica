"""Rutas para listar y obtener aplicaciones generadas."""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend_piloto.db import get_db
from backend_piloto.modelos import Generacion

router = APIRouter(prefix="/api/generaciones", tags=["generaciones"])


@router.get("/")
async def listar_generaciones(db: AsyncSession = Depends(get_db)) -> list[dict[str, object]]:
    result = await db.execute(
        select(Generacion).order_by(Generacion.creado_en.desc()).limit(20)  # type: ignore[attr-defined]
    )
    generaciones = result.scalars().all()
    return [
        {
            "id": g.id,
            "requerimiento": g.requerimiento[:200],
            "resumen": g.resumen,
            "etapas_completadas": g.etapas_completadas,
            "creado_en": g.creado_en.isoformat() if g.creado_en else None,
        }
        for g in generaciones
    ]


@router.get("/{generacion_id}")
async def obtener_generacion(
    generacion_id: int, db: AsyncSession = Depends(get_db)
) -> dict[str, object]:
    result = await db.execute(select(Generacion).where(Generacion.id == generacion_id))  # type: ignore[arg-type]
    g = result.scalar_one_or_none()
    if g is None:
        from fastapi import HTTPException, status

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Generación no encontrada"
        )
    return {
        "id": g.id,
        "requerimiento": g.requerimiento,
        "resumen": g.resumen,
        "etapas_completadas": g.etapas_completadas,
        "resultado_final": g.resultado_final,
        "entregables": g.entregables or [],
        "kpis": g.kpis or [],
        "ruta_accion": g.ruta_accion or [],
        "requisitos": g.requisitos or [],
        "wbs": g.wbs or [],
        "diccionario": g.diccionario or [],
        "creado_en": g.creado_en.isoformat() if g.creado_en else None,
    }
