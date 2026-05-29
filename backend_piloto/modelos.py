"""Modelos de datos del piloto comercial."""

import uuid
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum

from sqlalchemy import Column, JSON, Text
from sqlmodel import Field, SQLModel


def _utc_now() -> datetime:
    """Retorna un datetime naive en UTC compatible con TIMESTAMP WITHOUT TIME ZONE."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class EstadoVenta(str, Enum):
    """Estados posibles de una venta."""

    PENDIENTE = "pendiente"
    COMPLETADA = "completada"
    CANCELADA = "cancelada"


class Cliente(SQLModel, table=True):
    """Representa un cliente del sistema."""

    __tablename__ = "clientes"

    id: int | None = Field(default=None, primary_key=True)
    nombre: str = Field(index=True, min_length=1, max_length=150)
    correo: str = Field(unique=True, index=True, max_length=150)
    telefono: str | None = Field(default=None, max_length=50)
    creado_en: datetime = Field(default_factory=_utc_now)


class Producto(SQLModel, table=True):
    """Representa un producto catalogado."""

    __tablename__ = "productos"

    id: int | None = Field(default=None, primary_key=True)
    nombre: str = Field(index=True, min_length=1, max_length=150)
    descripcion: str | None = Field(default=None, max_length=500)
    precio: Decimal = Field(decimal_places=2, ge=0)
    stock: int = Field(default=0, ge=0)
    creado_en: datetime = Field(default_factory=_utc_now)


class Venta(SQLModel, table=True):
    """Registra una transacción de venta."""

    __tablename__ = "ventas"

    id: int | None = Field(default=None, primary_key=True)
    codigo: str = Field(unique=True, index=True, max_length=50)
    cliente_id: int = Field(foreign_key="clientes.id", index=True)
    producto_id: int = Field(foreign_key="productos.id", index=True)
    cantidad: int = Field(gt=0)
    total: Decimal = Field(decimal_places=2, ge=0)
    estado: EstadoVenta = Field(default=EstadoVenta.PENDIENTE)
    creado_en: datetime = Field(default_factory=_utc_now)


class MetricaEjecucion(SQLModel, table=True):
    """Métrica de ejecución de un agente en el ciclo SDLC.

    La clave primaria compuesta (tiempo, id) permite convertir la tabla
    en hypertable de TimescaleDB sin violar restricciones de unicidad.
    """

    __tablename__ = "metricas_ejecucion"

    tiempo: datetime = Field(primary_key=True, default_factory=_utc_now)
    id: str = Field(primary_key=True, default_factory=lambda: str(uuid.uuid4()))
    etapa: str = Field(index=True, max_length=50)
    agente: str = Field(index=True, max_length=50)
    estado: str = Field(max_length=20)
    duracion_ms: int | None = Field(default=None, ge=0)
    entregable_resumen: str | None = Field(default=None, max_length=500)
    metadata_json: dict[str, object] | None = Field(default=None, sa_column=Column(JSON))


class Usuario(SQLModel, table=True):
    """Usuario del panel de orquestación."""

    __tablename__ = "usuarios"

    id: int | None = Field(default=None, primary_key=True)
    username: str = Field(unique=True, index=True, max_length=100)
    password_hash: str = Field(max_length=255)
    rol: str = Field(default="operador", max_length=30)
    creado_en: datetime = Field(default_factory=_utc_now)


class Generacion(SQLModel, table=True):
    """Aplicación generada por un ciclo SDLC completo."""

    __tablename__ = "generaciones"

    id: int | None = Field(default=None, primary_key=True)
    requerimiento: str = Field(max_length=2000)
    resumen: str | None = Field(default=None, max_length=500)
    etapas_completadas: int = Field(default=0)
    resultado_final: str | None = Field(default=None, sa_column=Column(Text))
    entregables: list[dict[str, object]] | None = Field(default=None, sa_column=Column(JSON))
    kpis: list[dict[str, object]] | None = Field(default=None, sa_column=Column(JSON))
    ruta_accion: list[dict[str, object]] | None = Field(default=None, sa_column=Column(JSON))
    requisitos: list[dict[str, object]] | None = Field(default=None, sa_column=Column(JSON))
    wbs: list[dict[str, object]] | None = Field(default=None, sa_column=Column(JSON))
    diccionario: list[dict[str, object]] | None = Field(default=None, sa_column=Column(JSON))
    creado_en: datetime = Field(default_factory=_utc_now)
