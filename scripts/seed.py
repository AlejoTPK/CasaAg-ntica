"""Script para poblar la base de datos con datos de ejemplo del piloto."""

import asyncio
from decimal import Decimal

from sqlalchemy import select

from backend_piloto.db import async_session, init_db
from backend_piloto.modelos import Cliente, EstadoVenta, Producto, Venta


async def seed() -> None:
    """Inserta datos de prueba si las tablas están vacías."""
    await init_db()

    async with async_session() as session:
        result = await session.execute(select(Cliente).limit(1))
        if result.scalar_one_or_none():
            print("La base de datos ya contiene datos. Seed omitido.")
            return

        clientes = [
            Cliente(
                nombre="Alejandro C.", correo="alejandro@ejemplo.com", telefono="+57 300 111 2233"
            ),
            Cliente(
                nombre="Jaime Aguirre", correo="jaime@ejemplo.com", telefono="+57 300 444 5566"
            ),
            Cliente(
                nombre="Brayan Rendón", correo="brayan@ejemplo.com", telefono="+57 300 777 8899"
            ),
        ]
        session.add_all(clientes)
        await session.flush()

        productos = [
            Producto(
                nombre="Licencia Software Pro",
                descripcion="Licencia anual completa",
                precio=Decimal("450.00"),
                stock=100,
            ),
            Producto(
                nombre="Soporte Técnico",
                descripcion="Horas de soporte mensual",
                precio=Decimal("120.00"),
                stock=500,
            ),
            Producto(
                nombre="Consultoría Arquitectura",
                descripcion="Sesión de diseño técnico",
                precio=Decimal("890.00"),
                stock=50,
            ),
        ]
        session.add_all(productos)
        await session.flush()

        ventas = [
            Venta(
                codigo="V-001",
                cliente_id=clientes[0].id,
                producto_id=productos[0].id,
                cantidad=1,
                total=Decimal("450.00"),
                estado=EstadoVenta.COMPLETADA,
            ),
            Venta(
                codigo="V-002",
                cliente_id=clientes[1].id,
                producto_id=productos[1].id,
                cantidad=1,
                total=Decimal("120.00"),
                estado=EstadoVenta.COMPLETADA,
            ),
            Venta(
                codigo="V-003",
                cliente_id=clientes[2].id,
                producto_id=productos[2].id,
                cantidad=1,
                total=Decimal("890.00"),
                estado=EstadoVenta.PENDIENTE,
            ),
        ]
        session.add_all(ventas)
        await session.commit()

        print("Seed completado: 3 clientes, 3 productos, 3 ventas insertados.")


if __name__ == "__main__":
    asyncio.run(seed())
