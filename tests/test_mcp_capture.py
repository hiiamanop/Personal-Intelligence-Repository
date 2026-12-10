from __future__ import annotations

import json
from pathlib import Path

import anyio
from mcp import Client

from server.db import Database
from server.indexer import Indexer
from server.mcp_local import LocalBackend, McpRuntime
from server.mcp_tools import build_mcp_server
from server.retrieval import Retriever


def test_capture_note_mcp_tool(tmp_path: Path) -> None:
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
    (vault / "Inbox" / "note.md").write_text("# MCP Capture\n\nBody.\n", encoding="utf-8")

    captured_id = ""

    async def exercise() -> None:
        nonlocal captured_id
        async with Client(server) as client:
            status = await client.call_tool("capture_status", {})
            status_payload = json.loads(status.content[0].text)
            assert status_payload["inbox_count"] == 1

            result = await client.call_tool(
                "capture_note",
                {"path": "note.md"},
            )
            payload = json.loads(result.content[0].text)
            assert payload["status"] == "captured"
            captured_id = payload["record_id"]

    anyio.run(exercise)

    record = Retriever(db).get_record(captured_id)
    assert record is not None
    assert record.title == "MCP Capture"
    assert not (vault / "Inbox" / "note.md").exists()
