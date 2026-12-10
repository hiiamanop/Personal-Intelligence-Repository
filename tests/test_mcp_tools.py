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

from .helpers import write_record

READ_TOOLS = {
    "search_personal_knowledge",
    "get_knowledge_record",
    "get_relevant_context",
    "get_personal_profile",
    "get_project_context",
    "get_communication_preferences",
    "get_cognitive_preferences",
    "get_intellectual_standards",
    "search_external_evidence",
    "fetch_external_source",
    "get_evidence_record",
    "review_pending_memories",
    "get_memory_history",
    "capture_status",
}


def build_runtime(tmp_path: Path) -> tuple[McpRuntime, Database]:
    vault = tmp_path / "vault"
    db = Database(tmp_path / "pir.sqlite3")
    db.initialize()
    write_record(
        vault / "00-Identity" / "profile.md",
        "identity-ahmad-core",
        title="Ahmad Core Profile",
        domain="00-Identity",
        record_type="profile",
        body="# Profile\n\nAhmad is a software engineer building a Principal Software Engineer portfolio.",
    )
    write_record(
        vault / "04-Projects" / "pir.md",
        "project-pir",
        title="Personal Intelligence Repository",
        domain="04-Projects",
        record_type="project",
        body="# PIR\n\nThe project builds a personal intelligence repository.",
    )
    write_record(
        vault / "10-Intellectual-Standards" / "integrity.md",
        "standard-integrity",
        title="Intellectual Integrity",
        domain="10-Intellectual-Standards",
        record_type="standard",
        body="# Integrity\n\nTruth over agreement and evidence over speculation.",
    )
    Indexer(vault, db).rebuild()
    runtime = McpRuntime(retriever=Retriever(db), db=db)
    return runtime, db


def test_mcp_tools_are_read_only_and_audited(tmp_path: Path) -> None:
    runtime, db = build_runtime(tmp_path)
    server = build_mcp_server(LocalBackend(runtime))

    async def exercise() -> None:
        async with Client(server) as client:
            tools = await client.list_tools()
            names = {tool.name for tool in tools.tools}
            assert names == READ_TOOLS

            profile = await client.call_tool("get_personal_profile")
            payload = json.loads(profile.content[0].text)
            assert payload["id"] == "identity-ahmad-core"

            search = await client.call_tool(
                "search_personal_knowledge",
                {"query": "Principal Software Engineer", "limit": 5},
            )
            results = json.loads(search.content[0].text)
            assert any(item["id"] == "identity-ahmad-core" for item in results)

            context = await client.call_tool(
                "get_relevant_context",
                {"task": "personal intelligence repository", "limit": 5},
            )
            package = json.loads(context.content[0].text)
            assert package["count"] >= 1

    anyio.run(exercise)

    with db.connect() as connection:
        count = connection.execute(
            "SELECT COUNT(*) AS count FROM audit_log WHERE event_type = 'mcp_tool'"
        ).fetchone()["count"]
    assert count >= 3
