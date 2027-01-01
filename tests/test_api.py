from __future__ import annotations

import json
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
        search_provider="none",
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
        assert data["records"][0]["snippet"]

        strict_single = client.post(
            "/retrieve",
            json={"query": "principal", "strict": True, "fallback": False},
            headers=AUTH,
        )
        assert strict_single.status_code == 200
        assert strict_single.json()["count"] == 0

        no_match = client.post(
            "/retrieve",
            json={"query": "zzzznomatch", "fallback": False},
            headers=AUTH,
        )
        assert no_match.status_code == 200
        assert no_match.json()["count"] == 0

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


def test_memory_proposal_and_history(tmp_path: Path) -> None:
    settings = make_settings(tmp_path)
    app = create_app(settings)
    with TestClient(app) as client:
        unauthorized = client.post(
            "/memory/candidates",
            json={
                "title": "Unauthorized Memory",
                "domain": "03-Knowledge",
                "record_type": "knowledge",
                "content": "This should not be stored.",
            },
        )
        assert unauthorized.status_code == 401

        proposed = client.post(
            "/memory/candidates",
            json={
                "title": "Memory API Test",
                "domain": "03-Knowledge",
                "record_type": "knowledge",
                "content": "A test memory from the API.",
                "confidence": "confirmed",
                "source": "test",
            },
            headers=AUTH,
        )
        assert proposed.status_code == 200
        candidate = proposed.json()
        assert candidate["status"] == "pending"
        assert candidate["confidence"] == "observed"

        pending = client.get(
            "/memory/candidates",
            params={"status": "pending"},
            headers=AUTH,
        )
        assert pending.status_code == 200
        assert pending.json()["count"] == 1

        fetched = client.get(
            f"/memory/candidates/{candidate['id']}",
            headers=AUTH,
        )
        assert fetched.status_code == 200
        assert fetched.json()["id"] == candidate["id"]

        feedback = client.post(
            "/memory/feedback",
            json={"text": "Keep documentation direct and human.", "source": "test"},
            headers=AUTH,
        )
        assert feedback.status_code == 200
        assert feedback.json()["domain"] == "06-Feedback"

        history = client.get("/memory/history", headers=AUTH)
        assert history.status_code == 200
        assert history.json()["count"] >= 2


def test_evidence_endpoints(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr("server.evidence.validate_public_url", lambda url: url)
    settings = make_settings(tmp_path)
    app = create_app(settings)

    with TestClient(app) as client:
        unauthorized = client.get("/evidence")
        assert unauthorized.status_code == 401

        saved = client.post(
            "/evidence/references",
            json={
                "url": "https://fastapi.tiangolo.com/advanced/events/",
                "title": "FastAPI Lifespan",
                "finding": "FastAPI supports lifespan context managers.",
                "claim": "FastAPI supports lifespan context managers.",
            },
            headers=AUTH,
        )
        assert saved.status_code == 200
        record_id = saved.json()["record_id"]

        listing = client.get("/evidence", headers=AUTH)
        assert listing.status_code == 200
        assert listing.json()["count"] == 1

        record = client.get(f"/evidence/{record_id}", headers=AUTH)
        assert record.status_code == 200
        assert record.json()["record"]["domain"] == "08-Evidence"

        search = client.post(
            "/evidence/search",
            json={"query": "FastAPI", "max_results": 5, "include_local": True},
            headers=AUTH,
        )
        assert search.status_code == 200
        payload = search.json()
        assert payload["count"] >= 1
        assert any(result["record_id"] == record_id for result in payload["results"])
        assert payload["errors"]


def test_project_endpoint(tmp_path: Path) -> None:
    settings = make_settings(tmp_path)
    app = create_app(settings)

    with TestClient(app) as client:
        unauthorized = client.post("/projects", json={"name": "Denied"})
        assert unauthorized.status_code == 401

        created = client.post(
            "/projects",
            json={
                "name": "API Project",
                "description": "Created through the project API.",
                "subfolder": True,
            },
            headers=AUTH,
        )
        assert created.status_code == 200
        payload = created.json()
        assert payload["record_id"] == "project-api-project"
        assert payload["path"] == "04-Projects/api-project/project.md"
        assert payload["dashboard_link"] == "[[04-Projects/api-project/project]]"

        record = client.get("/records/project-api-project", headers=AUTH)
        assert record.status_code == 200
        assert record.json()["record"]["domain"] == "04-Projects"

        duplicate = client.post(
            "/projects",
            json={"name": "API Project", "subfolder": True},
            headers=AUTH,
        )
        assert duplicate.status_code == 400


def test_capture_endpoints(tmp_path: Path) -> None:
    settings = make_settings(tmp_path)
    inbox = settings.vault_path / "Inbox"
    inbox.mkdir(parents=True)
    (inbox / "note.md").write_text("# Captured Note\n\nBody.\n", encoding="utf-8")

    app = create_app(settings)
    with TestClient(app) as client:
        unauthorized = client.get("/capture/status")
        assert unauthorized.status_code == 401

        status = client.get("/capture/status", headers=AUTH)
        assert status.status_code == 200
        assert status.json()["inbox_count"] == 1

        captured = client.post(
            "/capture/note",
            json={"path": "note.md"},
            headers=AUTH,
        )
        assert captured.status_code == 200
        payload = captured.json()
        assert payload["status"] == "captured"
        assert payload["path"].startswith("03-Knowledge/")
        assert not (inbox / "note.md").exists()

        after = client.get("/capture/status", headers=AUTH)
        assert after.status_code == 200
        assert after.json()["inbox_count"] == 0


def test_project_attention_endpoint(tmp_path: Path) -> None:
    settings = make_settings(tmp_path)
    app = create_app(settings)
    repo = tmp_path / "repo"

    with TestClient(app) as client:
        unauthorized = client.get("/projects/attention")
        assert unauthorized.status_code == 401

        created = client.post(
            "/projects",
            json={
                "name": "Attention Project",
                "subfolder": True,
                "repo": str(repo),
            },
            headers=AUTH,
        )
        assert created.status_code == 200

        response = client.get(
            "/projects/attention",
            params={"directory": str(repo / "src")},
            headers=AUTH,
        )
        assert response.status_code == 200
        payload = response.json()
        assert payload["projects"] == 1
        assert payload["current"]["id"] == "project-attention-project"
        assert payload["attention"]


def test_worklog_endpoint(tmp_path: Path) -> None:
    settings = make_settings(tmp_path)
    app = create_app(settings)
    payload = {
        "title": "Work log endpoint",
        "goal": "Record the API work log flow.",
        "actions": ["Created the project.", "Appended this entry."],
        "decisions": ["Keep the log inside the project record."],
        "evidence": ["The API returned the updated record."],
        "next_step": "Continue with the CLI and MCP tools.",
        "status": "Active. The work log endpoint is wired.",
    }

    with TestClient(app) as client:
        unauthorized = client.post("/projects/project-api-project/log", json=payload)
        assert unauthorized.status_code == 401

        created = client.post(
            "/projects",
            json={"name": "API Project", "subfolder": True},
            headers=AUTH,
        )
        assert created.status_code == 200

        logged = client.post(
            "/projects/project-api-project/log",
            json=payload,
            headers=AUTH,
        )
        assert logged.status_code == 200
        result = logged.json()
        assert result["record_id"] == "project-api-project"
        assert result["version"] == 2

        record = client.get("/records/project-api-project", headers=AUTH)
        assert record.status_code == 200
        content = record.json()["record"]["content"]
        assert "Work log endpoint" in content
        assert "Active. The work log endpoint is wired." in content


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

        denied = client.post(
            "/retrieve",
            json={"query": "confidential", "include_restricted": True},
            headers=AUTH,
        )
        assert denied.status_code == 403
        assert "Admin scope" in denied.json()["detail"]

        denied_record = client.get(
            "/records/restricted-record",
            params={"include_restricted": "true"},
            headers=AUTH,
        )
        assert denied_record.status_code == 403

    admin_settings = Settings(
        vault_path=settings.vault_path,
        db_path=settings.db_path,
        watcher_enabled=False,
        api_token=None,
        search_provider="none",
    )
    token_path = admin_settings.db_path.parent / "api_token"
    token_path.write_text(
        json.dumps({"token": "admin-token", "scopes": ["read", "write", "admin"]}),
        encoding="utf-8",
    )
    admin_app = create_app(admin_settings)
    with TestClient(admin_app) as client:
        admin_headers = {"Authorization": "Bearer admin-token"}
        opted_in = client.post(
            "/retrieve",
            json={"query": "confidential", "include_restricted": True},
            headers=admin_headers,
        )
        assert opted_in.status_code == 200
        assert opted_in.json()["count"] == 1

        record = client.get(
            "/records/restricted-record",
            params={"include_restricted": "true"},
            headers=admin_headers,
        )
        assert record.status_code == 200
        assert record.json()["record"]["id"] == "restricted-record"

    with Database(settings.db_path).connect() as connection:
        denied_events = connection.execute(
            "SELECT COUNT(*) AS count FROM audit_log WHERE event_type = 'restricted_access_denied'"
        ).fetchone()["count"]
    assert denied_events == 2


def test_auth_events_are_audited_without_secrets(tmp_path: Path) -> None:
    settings = make_settings(tmp_path)
    app = create_app(settings)

    with TestClient(app) as client:
        bad = client.get(
            "/records",
            headers={"Authorization": "Bearer wrong-secret-token"},
        )
        assert bad.status_code == 401

        good = client.post(
            "/retrieve",
            json={"query": "principal", "fallback": False},
            headers=AUTH,
        )
        assert good.status_code == 200

    with Database(settings.db_path).connect() as connection:
        failed = connection.execute(
            "SELECT event_type, details FROM audit_log WHERE event_type = 'auth_failed'"
        ).fetchall()
        succeeded = connection.execute(
            "SELECT event_type, details FROM audit_log WHERE event_type = 'auth_succeeded'"
        ).fetchall()
    assert len(failed) == 1
    assert "/records" in failed[0]["details"]
    assert "wrong-secret-token" not in failed[0]["details"]
    assert succeeded
    assert all("test-token" not in row["details"] for row in succeeded + failed)


def test_feedback_whitespace_and_short_text(tmp_path: Path) -> None:
    settings = make_settings(tmp_path)
    app = create_app(settings)

    with TestClient(app) as client:
        whitespace = client.post(
            "/memory/feedback",
            json={"text": "   \n\t "},
            headers=AUTH,
        )
        assert whitespace.status_code == 400

        short = client.post(
            "/memory/feedback",
            json={"text": "ok"},
            headers=AUTH,
        )
        assert short.status_code == 200
        assert short.json()["title"].startswith("Feedback")


def test_restricted_memory_candidates_require_admin_scope(tmp_path: Path) -> None:
    settings = make_settings(tmp_path)
    app = create_app(settings)
    with TestClient(app) as client:
        proposed = client.post(
            "/memory/candidates",
            json={
                "title": "Restricted Pending Candidate",
                "domain": "07-Memory",
                "record_type": "memory",
                "content": "Restricted candidate body marker qxzv.",
                "sensitivity": "restricted",
            },
            headers=AUTH,
        )
        assert proposed.status_code == 200
        candidate_id = proposed.json()["id"]

        listed = client.get(
            "/memory/candidates",
            params={"status": "pending"},
            headers=AUTH,
        )
        assert listed.status_code == 200
        assert all(c["id"] != candidate_id for c in listed.json()["candidates"])

        denied = client.get(f"/memory/candidates/{candidate_id}", headers=AUTH)
        assert denied.status_code == 403

        history = client.get("/memory/history", headers=AUTH)
        assert history.status_code == 200
        assert candidate_id not in history.text
        assert "Restricted Pending Candidate" not in history.text

    admin_settings = Settings(
        vault_path=settings.vault_path,
        db_path=settings.db_path,
        watcher_enabled=False,
        api_token=None,
        search_provider="none",
    )
    (admin_settings.db_path.parent / "api_token").write_text(
        json.dumps({"token": "admin-token", "scopes": ["read", "write", "admin"]}),
        encoding="utf-8",
    )
    admin_headers = {"Authorization": "Bearer admin-token"}
    with TestClient(create_app(admin_settings)) as client:
        listed = client.get(
            "/memory/candidates",
            params={"status": "pending"},
            headers=admin_headers,
        )
        assert listed.status_code == 200
        rows = listed.json()["candidates"]
        assert any(row["id"] == candidate_id for row in rows)

        fetched = client.get(
            f"/memory/candidates/{candidate_id}",
            headers=admin_headers,
        )
        assert fetched.status_code == 200
        assert "qxzv" in fetched.json()["content"]

        admin_history = client.get("/memory/history", headers=admin_headers)
        assert admin_history.status_code == 200
        assert candidate_id in admin_history.text
