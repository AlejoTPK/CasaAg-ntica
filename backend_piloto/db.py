"""Configuración de base de datos asíncrona."""

from collections.abc import AsyncGenerator

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncConnection,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlmodel import SQLModel

from backend_piloto.config import config

engine = create_async_engine(
    config.database_url,
    echo=False,
    future=True,
    pool_size=10,
    max_overflow=5,
    pool_recycle=1800,
    pool_pre_ping=True,
)

async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def init_db() -> None:
    """Crea las tablas definidas en los modelos SQLModel."""
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
        await _init_hypertables(conn)


async def _init_hypertables(conn: AsyncConnection) -> None:
    """Convierte tablas de métricas en hypertables de TimescaleDB."""
    result = await conn.execute(
        text(
            "SELECT EXISTS ("
            "SELECT 1 FROM timescaledb_information.hypertables "
            "WHERE hypertable_name = 'metricas_ejecucion'"
            ")"
        )
    )
    exists = result.scalar()
    if not exists:
        await conn.execute(
            text("SELECT create_hypertable('metricas_ejecucion', 'tiempo', if_not_exists => TRUE)")
        )


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Provee una sesión de base de datos para inyección de dependencias."""
    async with async_session() as session:
        yield session
