import asyncio

from sqlalchemy import text

from backend_piloto.db import engine


async def check() -> None:
    async with engine.connect() as conn:
        result = await conn.execute(text("SELECT extname FROM pg_extension"))
        print("Extensions:", [r[0] for r in result.fetchall()])

        result = await conn.execute(
            text(
                "SELECT hypertable_name FROM timescaledb_information.hypertables "
                "WHERE hypertable_name = 'metricas_ejecucion'"
            )
        )
        rows = result.fetchall()
        print("Hypertables:", [r[0] for r in rows])


asyncio.run(check())
