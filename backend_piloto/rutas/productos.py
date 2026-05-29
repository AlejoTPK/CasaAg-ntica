"""Rutas CRUD para productos."""

from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend_piloto.auth import get_current_user
from backend_piloto.db import get_db
from backend_piloto.modelos import Producto, Usuario
from backend_piloto.schemas import PaginatedResponse, ProductoCreate, ProductoUpdate

router = APIRouter(prefix="/api/productos", tags=["productos"])


@router.get("/", response_model=PaginatedResponse)
async def listar_productos(
    offset: int = 0,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse:
    total = await db.scalar(select(func.count()).select_from(Producto)) or 0
    result = await db.execute(select(Producto).offset(offset).limit(limit))
    return PaginatedResponse(
        items=list(result.scalars().all()),
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get("/{producto_id}", response_model=Producto)
async def obtener_producto(
    producto_id: int,
    db: AsyncSession = Depends(get_db),
) -> Producto:
    """Obtiene un producto por su ID."""
    producto = await db.get(Producto, producto_id)
    if not producto:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Producto {producto_id} no encontrado",
        )
    return producto


@router.post("/", response_model=Producto, status_code=status.HTTP_201_CREATED)
async def crear_producto(
    payload: ProductoCreate,
    db: AsyncSession = Depends(get_db),
    _user: Usuario = Depends(get_current_user),
) -> Producto:
    """Crea un nuevo producto."""
    datos = payload.model_dump()
    datos["precio"] = Decimal(datos["precio"])
    producto = Producto(**datos)
    db.add(producto)
    await db.commit()
    await db.refresh(producto)
    return producto


@router.put("/{producto_id}", response_model=Producto)
async def actualizar_producto(
    producto_id: int,
    payload: ProductoUpdate,
    db: AsyncSession = Depends(get_db),
    _user: Usuario = Depends(get_current_user),
) -> Producto:
    """Actualiza los datos de un producto."""
    producto = await db.get(Producto, producto_id)
    if not producto:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Producto {producto_id} no encontrado",
        )
    datos = payload.model_dump(exclude_unset=True)
    if "precio" in datos:
        datos["precio"] = Decimal(datos["precio"])
    for campo, valor in datos.items():
        setattr(producto, campo, valor)
    await db.commit()
    await db.refresh(producto)
    return producto


@router.delete("/{producto_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_producto(
    producto_id: int,
    db: AsyncSession = Depends(get_db),
    _user: Usuario = Depends(get_current_user),
) -> None:
    """Elimina un producto permanentemente."""
    producto = await db.get(Producto, producto_id)
    if not producto:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Producto {producto_id} no encontrado",
        )
    await db.delete(producto)
    await db.commit()
