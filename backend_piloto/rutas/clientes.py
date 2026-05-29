"""Rutas CRUD para clientes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend_piloto.auth import get_current_user
from backend_piloto.db import get_db
from backend_piloto.modelos import Cliente, Usuario
from backend_piloto.schemas import ClienteCreate, ClienteUpdate, PaginatedResponse

router = APIRouter(prefix="/api/clientes", tags=["clientes"])


@router.get("/", response_model=PaginatedResponse)
async def listar_clientes(
    offset: int = 0,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse:
    total = await db.scalar(select(func.count()).select_from(Cliente)) or 0
    result = await db.execute(select(Cliente).offset(offset).limit(limit))
    return PaginatedResponse(
        items=list(result.scalars().all()),
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get("/{cliente_id}", response_model=Cliente)
async def obtener_cliente(
    cliente_id: int,
    db: AsyncSession = Depends(get_db),
) -> Cliente:
    """Obtiene un cliente por su ID."""
    cliente = await db.get(Cliente, cliente_id)
    if not cliente:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Cliente {cliente_id} no encontrado",
        )
    return cliente


@router.post("/", response_model=Cliente, status_code=status.HTTP_201_CREATED)
async def crear_cliente(
    payload: ClienteCreate,
    db: AsyncSession = Depends(get_db),
    _user: Usuario = Depends(get_current_user),
) -> Cliente:
    """Crea un nuevo cliente."""
    cliente = Cliente(**payload.model_dump())
    db.add(cliente)
    await db.commit()
    await db.refresh(cliente)
    return cliente


@router.put("/{cliente_id}", response_model=Cliente)
async def actualizar_cliente(
    cliente_id: int,
    payload: ClienteUpdate,
    db: AsyncSession = Depends(get_db),
    _user: Usuario = Depends(get_current_user),
) -> Cliente:
    """Actualiza los datos de un cliente."""
    cliente = await db.get(Cliente, cliente_id)
    if not cliente:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Cliente {cliente_id} no encontrado",
        )
    datos = payload.model_dump(exclude_unset=True)
    for campo, valor in datos.items():
        setattr(cliente, campo, valor)
    await db.commit()
    await db.refresh(cliente)
    return cliente


@router.delete("/{cliente_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_cliente(
    cliente_id: int,
    db: AsyncSession = Depends(get_db),
    _user: Usuario = Depends(get_current_user),
) -> None:
    """Elimina un cliente permanentemente."""
    cliente = await db.get(Cliente, cliente_id)
    if not cliente:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Cliente {cliente_id} no encontrado",
        )
    await db.delete(cliente)
    await db.commit()
