"""Shared test fixtures.

Every test gets its own SQLite file in a tmp_path, so tests never see each
other's rows and the suite can run in any order.
"""

import pytest
from fastapi.testclient import TestClient

from backend import db
from backend.main import app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("TASK_TRACKER_DB", str(tmp_path / "test.db"))
    db.init_db()
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def make_task(client):
    """Create a task and return its response body."""

    def _make_task(**overrides):
        payload = {"title": "Write the handover note"}
        payload.update(overrides)
        response = client.post("/api/tasks", json=payload)
        assert response.status_code == 201, response.text
        return response.json()

    return _make_task
