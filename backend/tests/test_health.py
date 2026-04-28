"""Minimal backend smoke tests."""

from fastapi.testclient import TestClient

from main import app


client = TestClient(app)


def test_healthcheck_returns_ok() -> None:
    """Health endpoint must be reachable on bootstrap."""
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
