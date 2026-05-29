"""Esquemas de entrada/salida para la API REST."""

import re
from typing import Any

from pydantic import field_validator
from sqlmodel import SQLModel

EMAIL_RE = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")
TELEFONO_RE = re.compile(r"^\+?\d[\d\s-]{6,19}$")


class ClienteCreate(SQLModel):
    """Payload para crear un cliente."""

    nombre: str
    correo: str
    telefono: str | None = None

    @field_validator("nombre")
    @classmethod
    def nombre_no_vacio(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("El nombre no puede estar vacío")
        return v.strip()

    @field_validator("correo")
    @classmethod
    def correo_valido(cls, v: str) -> str:
        if not EMAIL_RE.match(v):
            raise ValueError("Formato de correo inválido")
        return v

    @field_validator("telefono")
    @classmethod
    def telefono_valido(cls, v: str | None) -> str | None:
        if v is not None and not TELEFONO_RE.match(v):
            raise ValueError("Formato de teléfono inválido")
        return v


class ClienteUpdate(SQLModel):
    """Payload para actualizar un cliente."""

    nombre: str | None = None
    correo: str | None = None
    telefono: str | None = None

    @field_validator("correo")
    @classmethod
    def correo_valido(cls, v: str | None) -> str | None:
        if v is not None and not EMAIL_RE.match(v):
            raise ValueError("Formato de correo inválido")
        return v

    @field_validator("telefono")
    @classmethod
    def telefono_valido(cls, v: str | None) -> str | None:
        if v is not None and not TELEFONO_RE.match(v):
            raise ValueError("Formato de teléfono inválido")
        return v


class ProductoCreate(SQLModel):
    """Payload para crear un producto."""

    nombre: str
    descripcion: str | None = None
    precio: str
    stock: int = 0

    @field_validator("nombre")
    @classmethod
    def nombre_no_vacio(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("El nombre no puede estar vacío")
        return v.strip()

    @field_validator("stock")
    @classmethod
    def stock_no_negativo(cls, v: int) -> int:
        if v < 0:
            raise ValueError("El stock no puede ser negativo")
        return v


class ProductoUpdate(SQLModel):
    """Payload para actualizar un producto."""

    nombre: str | None = None
    descripcion: str | None = None
    precio: str | None = None
    stock: int | None = None


class VentaCreate(SQLModel):
    """Payload para crear una venta."""

    codigo: str
    cliente_id: int
    producto_id: int
    cantidad: int
    total: str

    @field_validator("cantidad")
    @classmethod
    def cantidad_positiva(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("La cantidad debe ser mayor a cero")
        return v


class VentaUpdate(SQLModel):
    """Payload para actualizar una venta."""

    estado: str | None = None
    cantidad: int | None = None
    total: str | None = None


class PaginatedResponse(SQLModel):
    """Respuesta paginada genérica."""

    items: list[Any]
    total: int
    offset: int
    limit: int
