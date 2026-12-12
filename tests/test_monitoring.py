"""Health endpoint and structured logging."""

import json
import logging

from sqlalchemy.exc import OperationalError

from app import __version__
from app.database import get_db
from app.logging_config import JsonFormatter
from app.main import app
from app.services.health_service import running_commit


def test_health_reports_database_and_version(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok", "version": __version__, "commit": None}


def test_health_returns_503_when_database_is_unreachable(client):
    class BrokenSession:
        def execute(self, *args, **kwargs):
            raise OperationalError("SELECT 1", {}, Exception("connection refused"))

    app.dependency_overrides[get_db] = lambda: BrokenSession()

    response = client.get("/health")

    assert response.status_code == 503
    assert response.json()["status"] == "error"
    assert response.json()["database"] == "unreachable"


def test_running_commit_is_shortened_from_render_environment(monkeypatch):
    monkeypatch.delenv("RENDER_GIT_COMMIT", raising=False)
    assert running_commit() is None

    monkeypatch.setenv("RENDER_GIT_COMMIT", "4196f88a1b2c3d4e5f60718293a4b5c6d7e8f901")
    assert running_commit() == "4196f88"


def test_json_formatter_writes_one_json_object_with_extra_fields():
    record = logging.LogRecord("app", logging.INFO, __file__, 1, "request", None, None)
    record.path = "/vehicles"
    record.status = 200

    entry = json.loads(JsonFormatter().format(record))

    assert entry["level"] == "INFO"
    assert entry["logger"] == "app"
    assert entry["message"] == "request"
    assert entry["path"] == "/vehicles"
    assert entry["status"] == 200
    assert "timestamp" in entry


def test_requests_are_logged_without_query_string(client, caplog):
    with caplog.at_level(logging.INFO, logger="app"):
        client.get("/vehicles?secret=should-not-appear")

    records = [r for r in caplog.records if r.name == "app" and r.getMessage() == "request"]
    assert len(records) == 1
    assert records[0].path == "/vehicles"
    assert records[0].status == 200
    assert records[0].method == "GET"
    # The test client (httpx) logs the full URL itself; only the application's own output is checked.
    assert "should-not-appear" not in JsonFormatter().format(records[0])
