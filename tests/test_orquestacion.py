"""Tests de endpoints de orquestación SDLC."""

from fastapi.testclient import TestClient


def _login(client: TestClient) -> str:
    resp = client.post(
        "/api/auth/login",
        json={"username": "admin", "password": "admin123"},
    )
    return resp.json()["access_token"]  # type: ignore[no-any-return]


def test_estado_orquestacion(client: TestClient) -> None:
    resp = client.get("/api/orquestacion/estado")
    assert resp.status_code == 200
    data = resp.json()
    assert "activo" in data


def test_orquestar_sin_auth(client: TestClient) -> None:
    resp = client.post("/api/orquestar", json={"requerimiento": "test"})
    assert resp.status_code == 401


def test_orquestar_sin_requerimiento(client: TestClient) -> None:
    token = _login(client)
    headers = {"Authorization": f"Bearer {token}"}
    resp = client.post("/api/orquestar", json={}, headers=headers)
    assert resp.status_code == 400


def test_aprobar_sin_auth(client: TestClient) -> None:
    resp = client.post("/api/aprobar", json={})
    assert resp.status_code == 401


def test_rechazar_sin_auth(client: TestClient) -> None:
    resp = client.post("/api/rechazar", json={"feedback": "mal"})
    assert resp.status_code == 401


def test_rechazar_sin_feedback(client: TestClient) -> None:
    token = _login(client)
    headers = {"Authorization": f"Bearer {token}"}
    resp = client.post("/api/rechazar", json={}, headers=headers)
    assert resp.status_code == 400
