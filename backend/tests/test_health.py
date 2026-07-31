from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app


def test_health_endpoint_reports_api_and_database_ok() -> None:
    client = TestClient(app, raise_server_exceptions=False)

    response = client.get("/api/v1/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["database"] == "ok"
    assert payload["app_name"] == "BD25 Crowd Insights API"
