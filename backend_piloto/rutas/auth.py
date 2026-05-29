"""Rutas de autenticación."""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, field_validator
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend_piloto.auth import (
    create_access_token,
    get_current_admin,
    get_current_user,
    hash_password,
    verify_password,
)
from backend_piloto.db import get_db
from backend_piloto.modelos import Usuario
from backend_piloto.seguridad import limiter

router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    username: str
    rol: str


class RegisterRequest(BaseModel):
    username: str
    password: str
    rol: str = "operador"

    @field_validator("username")
    @classmethod
    def username_no_vacio(cls, v: str) -> str:
        if not v.strip() or len(v.strip()) < 3:
            raise ValueError("El username debe tener al menos 3 caracteres")
        return v.strip()

    @field_validator("password")
    @classmethod
    def password_fuerte(cls, v: str) -> str:
        if len(v) < 6:
            raise ValueError("La contraseña debe tener al menos 6 caracteres")
        if len(v) > 72:
            raise ValueError("La contraseña no debe exceder 72 caracteres")
        return v


@router.post("/login", response_model=TokenResponse)
@limiter.limit("10/minute")
async def login(
    request: Request, payload: LoginRequest, db: AsyncSession = Depends(get_db)
) -> TokenResponse:
    result = await db.execute(select(Usuario).where(Usuario.username == payload.username))  # type: ignore[arg-type]
    usuario = result.scalar_one_or_none()
    if usuario is None or not verify_password(payload.password, usuario.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas",
        )
    token = create_access_token(data={"sub": usuario.username, "rol": usuario.rol})
    return TokenResponse(
        access_token=token,
        username=usuario.username,
        rol=usuario.rol,
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    db: AsyncSession = Depends(get_db),
    _admin: Usuario = Depends(get_current_admin),
) -> TokenResponse:
    existente = await db.execute(select(Usuario).where(Usuario.username == payload.username))  # type: ignore[arg-type]
    if existente.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El usuario ya existe",
        )
    usuario = Usuario(
        username=payload.username,
        password_hash=hash_password(payload.password),
        rol=payload.rol,
    )
    db.add(usuario)
    await db.commit()
    await db.refresh(usuario)
    token = create_access_token(data={"sub": usuario.username, "rol": usuario.rol})
    return TokenResponse(
        access_token=token,
        username=usuario.username,
        rol=usuario.rol,
    )


@router.get("/me")
async def me(current_user: Usuario = Depends(get_current_user)) -> dict[str, str]:
    return {"username": current_user.username, "rol": current_user.rol}
