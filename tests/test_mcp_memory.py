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
from server.retrieval import Retriever

WRITE_TOOLS = {
    "propose_memory",
    "submit_feedback",
    "save_research_reference",
    "create_project",
    "append_work_log",
    "capture_note",
    "capture_inbox",
}
READ_MEMORY_TOOLS = {"review_pending_memories", "get_memory_history"}


def build_runtime(tmp_path: Path) -> McpRuntime:
    vault = tmp_path / "vault"
    db = Database(tmp_path / "pir.sqlite3")
    db.initialize()
    indexer = Indexer(vault, db)
    return McpRuntime(
        retriever=Retriever(db),
        db=db,
        memory=MemoryService(vault, db, indexer),
    )


def test_write_tools_are_registered_only_with_write_scope(tmp_path: Path) -> None:
    runtime = build_runtime(tmp_path)

    async def exercise() -> None:
        read_only = build_mcp_server(LocalBackend(runtime), scopes={"read"})
        async with Client(read_only) as client:
            tools = await client.list_tools()
            names = {tool.name for tool in tools.tools}
            assert WRITE_TOOLS.isdisjoint(names)
            assert READ_MEMORY_TOOLS.issubset(names)

        writable = build_mcp_server(LocalBackend(runtime), scopes={"read", "write"})
        async with Client(writable) as client:
            tools = await client.list_tools()
            names = {tool.name for tool in tools.tools}
            assert WRITE_TOOLS.issubset(names)
            assert READ_MEMORY_TOOLS.issubset(names)

            proposed = await client.call_tool(
                "propose_memory",
                {
                    "title": "MCP Memory Note",
                    "domain": "03-Knowledge",
                    "record_type": "knowledge",
                    "content": "# Note\n\nA proposed memory from MCP.",
                    "confidence": "confirmed",
                },
            )
            candidate = json.loads(proposed.content[0].text)
            assert candidate["status"] == "pending"
            assert candidate["confidence"] == "observed"

            pending = await client.call_tool("review_pending_memories")
            pending_list = json.loads(pending.content[0].text)
            assert len(pending_list) == 1
            assert pending_list[0]["id"] == candidate["id"]

            history = await client.call_tool("get_memory_history")
            events = json.loads(history.content[0].text)
            assert any(event["event_type"] == "memory_candidate_proposed" for event in events)

    anyio.run(exercise)


def test_feedback_tool_creates_feedback_candidate(tmp_path: Path) -> None:
    runtime = build_runtime(tmp_path)
    server = build_mcp_server(LocalBackend(runtime), scopes={"read", "write"})

    async def exercise() -> None:
        async with Client(server) as client:
            result = await client.call_tool(
                "submit_feedback",
                {"text": "Avoid robotic documentation.", "source": "test"},
            )
            candidate = json.loads(result.content[0].text)
            assert candidate["domain"] == "06-Feedback"
            assert candidate["status"] == "pending"

    anyio.run(exercise)
