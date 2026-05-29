"""Tests básicos del backend piloto."""

from fastapi.testclient import TestClient


def test_health_check(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["servicio"] == "casa-agentica"


def test_panel_orquestacion(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "Orquestación" in response.text or "orquestacion" in response.text


def test_app_comercial(client: TestClient) -> None:
    response = client.get("/app")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "Dashboard" in response.text or "dashboard" in response.text
