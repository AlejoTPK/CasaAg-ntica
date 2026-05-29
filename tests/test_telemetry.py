"""Tests de telemetría y métricas de ejecución."""

from fastapi.testclient import TestClient


def test_metricas_endpoint_vacio(client: TestClient) -> None:
    resp = client.get("/api/metricas/")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
