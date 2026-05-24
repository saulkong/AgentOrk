"""API tests."""

import pytest
from fastapi.testclient import TestClient

from agentork.api.app import create_app

ROOT = __import__("pathlib").Path(__file__).parent.parent


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("AGENTORK_AUTH_DISABLED", "1")
    monkeypatch.chdir(ROOT)
    return TestClient(create_app())


def test_health(client) -> None:
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_auth_required_when_enabled(client, monkeypatch) -> None:
    monkeypatch.setenv("AGENTORK_AUTH_DISABLED", "0")
    monkeypatch.setenv("AGENTORK_API_KEY", "secret")
    c = TestClient(create_app())
    r = c.post("/api/v1/runs", json={})
    assert r.status_code == 401


def test_create_run(client) -> None:
    r = client.post(
        "/api/v1/runs",
        json={
            "config_path": "examples/sequential_pipeline.yaml",
            "inputs": {"seed": 1},
        },
    )
    assert r.status_code == 200
    data = r.json()
    assert "run_id" in data
