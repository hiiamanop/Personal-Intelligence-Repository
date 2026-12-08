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


def test_create_project_mcp_tool(tmp_path: Path) -> None:
    vault = tmp_path / "vault"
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
                "create_project",
                {
                    "name": "MCP Project",
                    "description": "Created through the MCP tool.",
                    "subfolder": True,
                },
            )
            payload = json.loads(result.content[0].text)
            assert payload["record_id"] == "project-mcp-project"
            assert payload["path"] == "04-Projects/mcp-project/project.md"
            assert payload["subfolder"] is True

    anyio.run(exercise)

    assert (vault / "04-Projects" / "mcp-project" / "project.md").exists()
    assert Retriever(db).get_record("project-mcp-project") is not None
