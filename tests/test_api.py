from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from server.api import create_app
from server.config import Settings
from server.db import Database

from .helpers import write_record

AUTH = {"Authorization": "Bearer test-token"}


def make_settings(tmp_path: Path) -> Settings:
    return Settings(
        vault_path=tmp_path / "vault",
        db_path=tmp_path / "pir.sqlite3",
        watcher_enabled=False,
        api_token="test-token",
    )


def test_health_and_retrieval(tmp_path: Path) -> None:
    settings = make_settings(tmp_path)
    write_record(
        settings.vault_path / "03-Knowledge" / "example.md",
        "example-record",
        title="Example Retrieval Record",
        body="# Example\n\nThis record explains principal engineer retrieval.",
    )

    app = create_app(settings)
    with TestClient(app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["record_count"] == 1
        assert health.json()["watcher_running"] is False
        assert health.json()["mcp_ready"] is True

        unauthorized = client.post("/retrieve", json={"query": "principal"})
        assert unauthorized.status_code == 401

        response = client.post(
            "/retrieve",
            json={"query": "principal engineer", "limit": 5},
            headers={**AUTH, "X-PIR-Tool": "search_personal_knowledge"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 1
        assert data["records"][0]["id"] == "example-record"
        assert data["records"][0]["path"] == "03-Knowledge/example.md"

        record = client.get("/records/example-record", headers=AUTH)
        assert record.status_code == 200
        assert record.json()["record"]["title"] == "Example Retrieval Record"

        records = client.get("/records", headers=AUTH)
        assert records.status_code == 200
        assert records.json()["count"] == 1

        missing = client.get("/records/missing", headers=AUTH)
        assert missing.status_code == 404

        reindex = client.post("/reindex", headers=AUTH)
        assert reindex.status_code == 200
        assert reindex.json()["indexed"] == 1
        assert reindex.json()["errors"] == []

        database = Database(settings.db_path)
        with database.connect() as connection:
            audit_count = connection.execute(
                "SELECT COUNT(*) AS count FROM audit_log WHERE event_type = 'mcp_tool'"
            ).fetchone()["count"]
        assert audit_count >= 1


def test_restricted_record_requires_opt_in(tmp_path: Path) -> None:
    settings = make_settings(tmp_path)
    write_record(
        settings.vault_path / "07-Memory" / "restricted" / "private.md",
        "restricted-record",
        title="Restricted Record",
        domain="07-Memory",
        record_type="memory",
        sensitivity="restricted",
        body="# Restricted\n\nA confidential detail.",
    )

    app = create_app(settings)
    with TestClient(app) as client:
        default = client.post(
            "/retrieve",
            json={"query": "confidential"},
            headers=AUTH,
        )
        assert default.status_code == 200
        assert default.json()["count"] == 0

        opted_in = client.post(
            "/retrieve",
            json={"query": "confidential", "include_restricted": True},
            headers=AUTH,
        )
        assert opted_in.status_code == 200
        assert opted_in.json()["count"] == 1
