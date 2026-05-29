"""Tests de integración para los endpoints CRUD del piloto comercial."""

import uuid

from fastapi.testclient import TestClient


def test_flujo_completo(client: TestClient) -> None:
    correo_unico = f"test_{uuid.uuid4().hex[:8]}@ejemplo.com"

    resp = client.post(
        "/api/auth/login",
        json={"username": "admin", "password": "admin123"},
    )
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"

    payload_cliente = {
        "nombre": "Cliente Test",
        "correo": correo_unico,
        "telefono": "+57 300 000 0000",
    }
    resp = client.post("/api/clientes/", json=payload_cliente, headers=headers)
    assert resp.status_code == 201
    data = resp.json()
    assert data["nombre"] == payload_cliente["nombre"]

    resp = client.get("/api/clientes/")
    assert resp.status_code == 200
    data = resp.json()
    assert any(c["correo"] == correo_unico for c in data["items"])

    payload_producto = {
        "nombre": "Producto Test",
        "descripcion": "Descripción de prueba",
        "precio": "99.99",
        "stock": 10,
    }
    resp = client.post("/api/productos/", json=payload_producto, headers=headers)
    assert resp.status_code == 201
    data = resp.json()
    assert data["nombre"] == payload_producto["nombre"]

    resp = client.get("/api/dashboard/")
    assert resp.status_code == 200
    data = resp.json()
    assert "clientes" in data
    assert "productos" in data
    assert "ventas" in data

    resp = client.get("/api/ventas/enriquecidas/")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
