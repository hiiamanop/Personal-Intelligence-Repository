from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

import anyio
import pytest
from fastapi.testclient import TestClient
from mcp import Client
from mcp.types import Implementation

from server.api import create_app
from server.attribution import (
    agent_writer,
    canonical_writer,
    normalize_timestamp,
    normalize_writer,
    utc_now,
)
from server.capture import capture_note
from server.config import Settings
from server.context_block import render_context
from server.db import MIGRATIONS_DIR, Database
from server.evidence import EvidenceService
from server.indexer import Indexer
from server.mcp_bridge import HttpBackend
from server.mcp_local import LocalBackend, McpRuntime
from server.mcp_tools import build_mcp_server
from server.memory import MemoryService
from server.models import EvidenceReferenceRequest
from server.projects import append_work_log, create_project
from server.retrieval import Retriever
from server.vault import parse_frontmatter_text


AUTH = {"Authorization": "Bearer test-token"}


def make_runtime(tmp_path: Path) -> tuple[McpRuntime, Database, Path]:
    vault = tmp_path / "vault"
    (vault / "Inbox").mkdir(parents=True)
    db = Database(tmp_path / "pir.sqlite3")
    db.initialize()
    indexer = Indexer(vault, db)
    retriever = Retriever(db)
    memory = MemoryService(vault, db, indexer)
    evidence = EvidenceService(vault, db, indexer, retriever)
    runtime = McpRuntime(
        retriever=retriever,
        db=db,
        memory=memory,
        evidence=evidence,
        vault_path=vault,
        indexer=indexer,
    )
    return runtime, db, vault


def test_attribution_helpers() -> None:
    assert normalize_writer("  opencode\n1.0  ") == "opencode 1.0"
    assert normalize_writer("agént\r\nvalue") == "ag-nt value"
    assert canonical_writer("opencode") == "agent:opencode"
    assert canonical_writer("owner") == "owner"
    assert canonical_writer("service") == "service"
    assert canonical_writer("agent:claude/2.0") == "agent:claude/2.0"
    assert agent_writer("opencode", "1.2.3") == "agent:opencode/1.2.3"
    assert normalize_timestamp("2026-12-24T09:00:00+00:00") == "2026-12-24T09:00:00Z"
    assert normalize_timestamp("2026-12-24") == "2026-12-24T00:00:00Z"
    assert normalize_timestamp("not-a-timestamp") is None
    assert utc_now().endswith("Z")


def test_mcp_writes_record_client_identity_and_timestamp(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("server.evidence.validate_public_url", lambda url: url)
    runtime, db, vault = make_runtime(tmp_path)
    (vault / "Inbox" / "mcp-note.md").write_text(
        "# Captured Through MCP\n\nUser-authored note body.",
        encoding="utf-8",
    )
    server = build_mcp_server(LocalBackend(runtime), scopes={"read", "write"})
    client_info = Implementation(name="opencode", version="1.2.3")
    payloads: dict[str, dict] = {}

    async def exercise() -> None:
        async with Client(server, client_info=client_info) as client:
            proposed = await client.call_tool(
                "propose_memory",
                {
                    "title": "Attributed Memory",
                    "domain": "03-Knowledge",
                    "record_type": "knowledge",
                    "content": "Memory content written by an agent.",
                },
            )
            payloads["candidate"] = json.loads(proposed.content[0].text)

            project = await client.call_tool(
                "create_project",
                {"name": "Attributed Project", "subfolder": True},
            )
            payloads["project"] = json.loads(project.content[0].text)

            logged = await client.call_tool(
                "append_work_log",
                {
                    "project": "project-attributed-project",
                    "title": "Attributed work",
                    "goal": "Check writer attribution.",
                    "actions": ["Called append_work_log through MCP."],
                },
            )
            payloads["worklog"] = json.loads(logged.content[0].text)

            evidence = await client.call_tool(
                "save_research_reference",
                {
                    "url": "https://fastapi.tiangolo.com/advanced/events/",
                    "title": "Attributed Evidence",
                    "finding": "Evidence saved through MCP.",
                },
            )
            payloads["evidence"] = json.loads(evidence.content[0].text)

            captured = await client.call_tool(
                "capture_note",
                {"path": "Inbox/mcp-note.md"},
            )
            payloads["capture"] = json.loads(captured.content[0].text)

    anyio.run(exercise)
    expected_writer = "agent:opencode/1.2.3"

    candidate = payloads["candidate"]
    assert candidate["proposed_by"] == expected_writer
    assert candidate["proposed_at"].endswith("Z")
    runtime.memory.approve(candidate["id"])
    memory_hit = Retriever(db).get_record("knowledge-attributed-memory")
    assert memory_hit is not None
    assert memory_hit.created_by == expected_writer
    assert memory_hit.created_at is not None
    assert memory_hit.created_at == datetime.fromisoformat(
        candidate["proposed_at"].replace("Z", "+00:00")
    )
    assert memory_hit.updated_by == "owner"
    assert memory_hit.updated_at is not None

    project = payloads["project"]
    project_path = vault / project["path"]
    project_data, project_body = parse_frontmatter_text(
        project_path.read_text(encoding="utf-8")
    )
    assert project_data is not None
    assert project_data["created_by"] == expected_writer
    assert project_data["updated_by"] == expected_writer
    assert project_data["created_at"]
    assert project_data["updated_at"]
    assert "Written by agent:opencode/1.2.3 at " in project_body
    assert re.search(
        r"Written by agent:opencode/1\.2\.3 at \d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z\.",
        project_body,
    )

    evidence = payloads["evidence"]
    evidence_hit = Retriever(db).get_record(evidence["record_id"])
    assert evidence_hit is not None
    assert evidence_hit.created_by == expected_writer
    assert evidence_hit.updated_by == expected_writer
    assert evidence_hit.created_at is not None
    assert evidence_hit.updated_at is not None
    evidence_data, _ = parse_frontmatter_text(
        (vault / evidence["path"]).read_text(encoding="utf-8")
    )
    assert evidence_data is not None
    assert evidence_data["created_by"] == expected_writer
    assert evidence_data["verification"] == "retrieved-source"

    capture = payloads["capture"]
    capture_hit = Retriever(db).get_record(capture["record_id"])
    assert capture_hit is not None
    assert capture_hit.created_by == "owner"
    assert capture_hit.updated_by == expected_writer
    assert capture_hit.created_at is not None
    assert capture_hit.updated_at is not None

    dashboard = Retriever(db).get_record("dashboard-project-register")
    assert dashboard is not None
    assert dashboard.created_by == "service"
    assert dashboard.updated_by == "service"

    with db.connect() as connection:
        rows = connection.execute(
            "SELECT details FROM audit_log WHERE event_type = 'mcp_tool'"
        ).fetchall()
    tool_details = [json.loads(row["details"]) for row in rows]
    assert any(
        item.get("tool") == "save_research_reference"
        and item.get("writer") == expected_writer
        for item in tool_details
    )


def test_agent_override_labels_generic_mcp_client(tmp_path: Path) -> None:
    runtime, db, _ = make_runtime(tmp_path)
    server = build_mcp_server(
        LocalBackend(runtime),
        scopes={"read", "write"},
        agent_override="work-agent",
    )

    async def exercise() -> dict:
        async with Client(
            server,
            client_info=Implementation(name="generic-client", version="0.1"),
        ) as client:
            proposed = await client.call_tool(
                "propose_memory",
                {
                    "title": "Overridden Agent Memory",
                    "domain": "03-Knowledge",
                    "record_type": "knowledge",
                    "content": "The override should label this candidate.",
                },
            )
            return json.loads(proposed.content[0].text)

    candidate = anyio.run(exercise)
    assert candidate["proposed_by"] == "agent:work-agent"
    stored = MemoryService(tmp_path / "vault", db, Indexer(tmp_path / "vault", db)).get_candidate(
        candidate["id"]
    )
    assert stored.proposed_by == "agent:work-agent"


def test_owner_writes_and_service_dashboards_are_attributed(tmp_path: Path) -> None:
    runtime, db, vault = make_runtime(tmp_path)
    create_project(
        vault,
        db,
        runtime.indexer,
        name="Owner Project",
        subfolder=True,
    )
    project_hit = Retriever(db).get_record("project-owner-project")
    assert project_hit is not None
    assert project_hit.created_by == "owner"
    assert project_hit.updated_by == "owner"
    assert project_hit.created_at is not None
    assert project_hit.updated_at is not None

    append_work_log(
        vault,
        db,
        runtime.indexer,
        project="project-owner-project",
        title="Owner work",
        goal="Verify owner attribution.",
        actions=["Appended a work log entry."],
    )
    updated_hit = Retriever(db).get_record("project-owner-project")
    assert updated_hit is not None
    assert updated_hit.created_by == "owner"
    assert updated_hit.updated_by == "owner"
    assert updated_hit.created_at is not None
    assert updated_hit.updated_at is not None
    _, body = parse_frontmatter_text(
        (vault / "04-Projects" / "owner-project" / "project.md").read_text(
            encoding="utf-8"
        )
    )
    assert re.search(
        r"Written by owner at \d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z\.",
        body,
    )

    dashboard = Retriever(db).get_record("dashboard-project-register")
    assert dashboard is not None
    assert dashboard.created_by == "service"
    assert dashboard.updated_by == "service"

    (vault / "Inbox" / "owner-note.md").write_text(
        "# Owner Note\n\nCaptured by the owner.",
        encoding="utf-8",
    )
    captured = capture_note(vault, db, runtime.indexer, "Inbox/owner-note.md")
    captured_hit = Retriever(db).get_record(captured.record_id)
    assert captured_hit is not None
    assert captured_hit.created_by == "owner"
    assert captured_hit.updated_by == "owner"
    assert captured_hit.created_at is not None


def test_evidence_approval_preserves_author_and_updates_writer(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("server.evidence.validate_public_url", lambda url: url)
    vault = tmp_path / "vault"
    db = Database(tmp_path / "pir.sqlite3")
    db.initialize()
    indexer = Indexer(vault, db)
    retriever = Retriever(db)
    service = EvidenceService(vault, db, indexer, retriever)
    result = service.save_reference(
        EvidenceReferenceRequest(
            url="https://fastapi.tiangolo.com/advanced/events/",
            title="Writer Evidence",
            finding="Evidence authored by an agent.",
        ),
        writer="agent:claude/2.0",
    )
    saved = retriever.get_record(result.record_id)
    assert saved is not None
    assert saved.created_by == "agent:claude/2.0"
    assert saved.updated_by == "agent:claude/2.0"
    assert saved.created_at is not None
    assert saved.updated_at is not None

    verified = service.verify_reference(result.record_id, note="checked")
    assert verified.created_by == "agent:claude/2.0"
    assert verified.updated_by == "owner"
    assert verified.updated_at is not None
    assert verified.updated_at >= verified.created_at  # type: ignore[operator]

    pending = service.save_reference(
        EvidenceReferenceRequest(
            url="https://fastapi.tiangolo.com/advanced/events/",
            title="Auto Verified Evidence",
            finding="Evidence verified by local configuration.",
        ),
        writer="agent:claude/2.0",
    )
    auto_service = EvidenceService(vault, db, indexer, retriever, auto_verify=True)
    auto_service.auto_verify_pending()
    auto_verified = retriever.get_record(pending.record_id)
    assert auto_verified is not None
    assert auto_verified.created_by == "agent:claude/2.0"
    assert auto_verified.updated_by == "service"


def test_http_writer_headers_reach_record_and_approval(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("server.evidence.validate_public_url", lambda url: url)
    settings = Settings(
        vault_path=tmp_path / "vault",
        db_path=tmp_path / "pir.sqlite3",
        watcher_enabled=False,
        api_token="test-token",
        search_provider="none",
        evidence_auto_verify=False,
    )
    app = create_app(settings)
    tool_headers = {
        **AUTH,
        "X-PIR-Tool": "save_research_reference",
        "X-PIR-Agent": "opencode/1.2.3",
    }
    with TestClient(app) as client:
        saved = client.post(
            "/evidence/references",
            json={
                "url": "https://fastapi.tiangolo.com/advanced/events/",
                "title": "HTTP Writer Evidence",
                "finding": "Evidence saved through the HTTP header path.",
            },
            headers=tool_headers,
        )
        assert saved.status_code == 200
        record_id = saved.json()["record_id"]
        record = client.get(f"/evidence/{record_id}", headers=AUTH)
        assert record.status_code == 200
        hit = record.json()["record"]
        assert hit["created_by"] == "agent:opencode/1.2.3"
        assert hit["updated_by"] == "agent:opencode/1.2.3"
        assert hit["created_at"]
        assert hit["updated_at"]

        approved = client.post(f"/evidence/{record_id}/verify", headers=AUTH)
        assert approved.status_code == 200
        approved_hit = approved.json()["record"]
        assert approved_hit["created_by"] == "agent:opencode/1.2.3"
        assert approved_hit["updated_by"] == "owner"
        assert approved_hit["updated_at"]

    path = settings.vault_path / "08-Evidence" / f"{record_id}.md"
    data, _ = parse_frontmatter_text(path.read_text(encoding="utf-8"))
    assert data is not None
    assert data["created_by"] == "agent:opencode/1.2.3"
    assert data["updated_by"] == "owner"
    with Database(settings.db_path).connect() as connection:
        row = connection.execute(
            "SELECT actor, details FROM audit_log WHERE event_type = 'evidence_verified'"
        ).fetchone()
    assert row["actor"] == "owner"
    assert json.loads(row["details"])["writer"] == "owner"


def test_bridge_sends_writer_header_only_for_writes() -> None:
    backend = HttpBackend("http://127.0.0.1:8765", "token")
    write_headers = backend._headers("propose_memory", "agent:opencode/1.2.3")
    assert write_headers["X-PIR-Agent"] == "agent:opencode/1.2.3"
    assert write_headers["X-PIR-Tool"] == "propose_memory"
    read_headers = backend._headers("search_personal_knowledge")
    assert "X-PIR-Agent" not in read_headers


def test_context_block_shows_writer() -> None:
    block = render_context(
        [
            {
                "id": "knowledge-example",
                "title": "Example",
                "domain": "03-Knowledge",
                "confidence": "confirmed",
                "sensitivity": "private",
                "created_by": "agent:opencode/1.2.3",
                "sources": ["conversation:2026-12-24"],
                "snippet": "A short snippet.",
            }
        ]
    )
    assert "by agent:opencode/1.2.3" in block


def test_migration_adds_attribution_and_lifecycle_columns(tmp_path: Path) -> None:
    db = Database(tmp_path / "old.sqlite3")
    with db.connect() as connection:
        connection.execute(
            "CREATE TABLE schema_migrations (version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL)"
        )
        for version, name in (
            (1, "001_initial.sql"),
            (2, "002_memory_candidate_metadata.sql"),
        ):
            connection.executescript(
                (MIGRATIONS_DIR / name).read_text(encoding="utf-8")
            )
            connection.execute(
                "INSERT INTO schema_migrations(version, applied_at) VALUES (?, datetime('now'))",
                (version,),
            )
        connection.commit()

    db.initialize()

    with db.connect() as connection:
        record_columns = {
            row["name"] for row in connection.execute("PRAGMA table_info(records)")
        }
        candidate_columns = {
            row["name"]
            for row in connection.execute("PRAGMA table_info(memory_candidates)")
        }
        versions = {
            row["version"]
            for row in connection.execute("SELECT version FROM schema_migrations")
        }
    assert {"created_by", "created_at", "updated_by", "updated_at"} <= record_columns
    assert {"status", "supersedes", "superseded_by"} <= record_columns
    assert "proposed_by" in candidate_columns
    assert versions == {1, 2, 3, 4}
