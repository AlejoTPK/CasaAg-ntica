"""Rutas CRUD para ventas."""

from decimal import Decimal
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend_piloto.auth import get_current_user
from backend_piloto.db import get_db
from backend_piloto.modelos import Cliente, Producto, Usuario, Venta
from backend_piloto.schemas import PaginatedResponse, VentaCreate, VentaUpdate

router = APIRouter(prefix="/api/ventas", tags=["ventas"])


@router.get("/", response_model=PaginatedResponse)
async def listar_ventas(
    offset: int = 0,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse:
    total = await db.scalar(select(func.count()).select_from(Venta)) or 0
    result = await db.execute(select(Venta).offset(offset).limit(limit))
    return PaginatedResponse(
        items=list(result.scalars().all()),
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get("/{venta_id}", response_model=Venta)
async def obtener_venta(
    venta_id: int,
    db: AsyncSession = Depends(get_db),
) -> Venta:
    """Obtiene una venta por su ID."""
    venta = await db.get(Venta, venta_id)
    if not venta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Venta {venta_id} no encontrada",
        )
    return venta


@router.post("/", response_model=Venta, status_code=status.HTTP_201_CREATED)
async def crear_venta(
    payload: VentaCreate,
    db: AsyncSession = Depends(get_db),
    _user: Usuario = Depends(get_current_user),
) -> Venta:
    """Registra una nueva venta."""
    datos = payload.model_dump()
    datos["total"] = Decimal(datos["total"])
    venta = Venta(**datos)
    db.add(venta)
    await db.commit()
    await db.refresh(venta)
    return venta


@router.put("/{venta_id}", response_model=Venta)
async def actualizar_venta(
    venta_id: int,
    payload: VentaUpdate,
    db: AsyncSession = Depends(get_db),
    _user: Usuario = Depends(get_current_user),
) -> Venta:
    """Actualiza los datos de una venta."""
    venta = await db.get(Venta, venta_id)
    if not venta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Venta {venta_id} no encontrada",
        )
    datos = payload.model_dump(exclude_unset=True)
    if "total" in datos:
        datos["total"] = Decimal(datos["total"])
    for campo, valor in datos.items():
        setattr(venta, campo, valor)
    await db.commit()
    await db.refresh(venta)
    return venta


@router.get("/enriquecidas/")
async def listar_ventas_enriquecidas(
    db: AsyncSession = Depends(get_db),
) -> list[dict[str, Any]]:
    """Lista ventas con nombre de cliente y producto incluidos."""
    stmt = (
        select(  # type: ignore[call-overload]
            Venta.id,
            Venta.codigo,
            Venta.cantidad,
            Venta.total,
            Venta.estado,
            Cliente.nombre.label("cliente_nombre"),  # type: ignore[attr-defined]
            Producto.nombre.label("producto_nombre"),  # type: ignore[attr-defined]
        )
        .join(Cliente, Venta.cliente_id == Cliente.id)
        .join(Producto, Venta.producto_id == Producto.id)
        .order_by(Venta.id)
    )
    result = await db.execute(stmt)
    filas = result.mappings().all()
    return [dict(fila) for fila in filas]


@router.delete("/{venta_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_venta(
    venta_id: int,
    db: AsyncSession = Depends(get_db),
    _user: Usuario = Depends(get_current_user),
) -> None:
    """Elimina una venta permanentemente."""
    venta = await db.get(Venta, venta_id)
    if not venta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Venta {venta_id} no encontrada",
        )
    await db.delete(venta)
    await db.commit()
