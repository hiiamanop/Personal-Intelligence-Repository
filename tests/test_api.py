from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from server.api import create_app
from server.config import Settings

from .helpers import write_record


def make_settings(tmp_path: Path) -> Settings:
    return Settings(
        vault_path=tmp_path / "vault",
        db_path=tmp_path / "pir.sqlite3",
        watcher_enabled=False,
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

        response = client.post(
            "/retrieve",
            json={"query": "principal engineer", "limit": 5},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 1
        assert data["records"][0]["id"] == "example-record"
        assert data["records"][0]["path"] == "03-Knowledge/example.md"

        record = client.get("/records/example-record")
        assert record.status_code == 200
        assert record.json()["record"]["title"] == "Example Retrieval Record"

        missing = client.get("/records/missing")
        assert missing.status_code == 404

        reindex = client.post("/reindex")
        assert reindex.status_code == 200
        assert reindex.json()["indexed"] == 1
        assert reindex.json()["errors"] == []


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
        default = client.post("/retrieve", json={"query": "confidential"})
        assert default.status_code == 200
        assert default.json()["count"] == 0

        opted_in = client.post(
            "/retrieve",
            json={"query": "confidential", "include_restricted": True},
        )
        assert opted_in.status_code == 200
        assert opted_in.json()["count"] == 1
