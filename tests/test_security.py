from __future__ import annotations

import json
from pathlib import Path

import anyio
from mcp import Client

from server.db import Database
from server.indexer import Indexer
from server.mcp_local import LocalBackend, McpRuntime
from server.mcp_tools import build_mcp_server
from server.memory import MemoryService
from server.models import MemoryProposal
from server.retrieval import Retriever

from .helpers import write_record

FORBIDDEN_APPROVAL_TOOLS = {
    "approve_memory",
    "reject_memory",
    "consolidate_memory",
    "delete_record",
    "permission_change",
}


def build_restricted_runtime(tmp_path: Path) -> tuple[McpRuntime, Database, str]:
    vault = tmp_path / "vault"
    db = Database(tmp_path / "pir.sqlite3")
    db.initialize()
    write_record(
        vault / "07-Memory" / "restricted" / "private.md",
        "restricted-record",
        title="Restricted Record",
        domain="07-Memory",
        record_type="memory",
        sensitivity="restricted",
        body="# Restricted\n\nRestricted indexed marker zxqv.",
    )
    indexer = Indexer(vault, db)
    indexer.rebuild()
    memory = MemoryService(vault, db, indexer)
    memory.propose(
        MemoryProposal(
            title="Public Pending Candidate",
            domain="03-Knowledge",
            record_type="knowledge",
            content="A normal pending candidate.",
            confidence="unverified",
            sensitivity="private",
            source="test",
        )
    )
    restricted_candidate = memory.propose(
        MemoryProposal(
            title="Restricted Pending Candidate",
            domain="07-Memory",
            record_type="memory",
            content="Restricted pending marker zxqv.",
            confidence="unverified",
            sensitivity="restricted",
            source="test",
        )
    )
    runtime = McpRuntime(
        retriever=Retriever(db),
        db=db,
        memory=memory,
        vault_path=vault,
        indexer=indexer,
    )
    return runtime, db, restricted_candidate.id


def test_mcp_restricted_access_requires_admin_scope(tmp_path: Path) -> None:
    runtime, _, restricted_candidate_id = build_restricted_runtime(tmp_path)
    standard = build_mcp_server(LocalBackend(runtime), scopes={"read", "write"})
    admin = build_mcp_server(LocalBackend(runtime), scopes={"read", "write", "admin"})

    async def exercise() -> None:
        async with Client(standard) as client:
            for tool, args in [
                ("search_personal_knowledge", {"query": "zxqv", "include_restricted": True}),
                ("get_knowledge_record", {"record_id": "restricted-record", "include_restricted": True}),
                ("get_relevant_context", {"task": "zxqv", "include_restricted": True}),
            ]:
                result = await client.call_tool(tool, args)
                assert result.is_error is True
                assert "Admin scope required" in result.content[0].text

            pending = await client.call_tool("review_pending_memories", {})
            pending_text = pending.content[0].text
            assert "Public Pending Candidate" in pending_text
            assert restricted_candidate_id not in pending_text
            assert "Restricted pending marker" not in pending_text

            history = await client.call_tool("get_memory_history", {})
            history_text = history.content[0].text
            assert restricted_candidate_id not in history_text
            assert "Restricted Pending Candidate" not in history_text

            tools = await client.list_tools()
            names = {tool.name for tool in tools.tools}
            assert FORBIDDEN_APPROVAL_TOOLS.isdisjoint(names)

        async with Client(admin) as client:
            hits = await client.call_tool(
                "search_personal_knowledge",
                {"query": "zxqv", "include_restricted": True},
            )
            assert any(
                row["id"] == "restricted-record"
                for row in json.loads(hits.content[0].text)
            )

            record = await client.call_tool(
                "get_knowledge_record",
                {"record_id": "restricted-record", "include_restricted": True},
            )
            assert json.loads(record.content[0].text)["sensitivity"] == "restricted"

            pending = await client.call_tool("review_pending_memories", {})
            rows = json.loads(pending.content[0].text)
            assert any(row["id"] == restricted_candidate_id for row in rows)

            history = await client.call_tool("get_memory_history", {})
            assert restricted_candidate_id in history.content[0].text

    anyio.run(exercise)


def test_mcp_capture_path_failure_is_clean_and_audited(tmp_path: Path) -> None:
    vault = tmp_path / "vault"
    (vault / "Inbox").mkdir(parents=True)
    db = Database(tmp_path / "pir.sqlite3")
    db.initialize()
    indexer = Indexer(vault, db)
    runtime = McpRuntime(
        retriever=Retriever(db),
        db=db,
        vault_path=vault,
        indexer=indexer,
    )
    server = build_mcp_server(LocalBackend(runtime), scopes={"read", "write"})

    async def exercise() -> None:
        async with Client(server) as client:
            result = await client.call_tool(
                "capture_note",
                {"path": "../07-Memory/restricted/private.md"},
            )
            assert result.is_error is True
            assert "Only files under vault/Inbox" in result.content[0].text

    anyio.run(exercise)

    with db.connect() as connection:
        rows = connection.execute(
            "SELECT details FROM audit_log WHERE event_type = 'capture_path_rejected'"
        ).fetchall()
    assert len(rows) == 1
    assert "07-Memory/restricted/private.md" in rows[0]["details"]
