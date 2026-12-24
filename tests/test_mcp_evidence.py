from __future__ import annotations

import json
from pathlib import Path

import anyio
import pytest
from mcp import Client

from server.db import Database
from server.evidence import EvidenceService, SearchResult
from server.indexer import Indexer
from server.mcp_local import LocalBackend, McpRuntime
from server.mcp_tools import build_mcp_server
from server.retrieval import Retriever


class FakeProvider:
    name = "fake"

    def search(self, query: str, max_results: int) -> list[SearchResult]:
        return [
            SearchResult(
                title="Example Evidence",
                url="https://example.com/source",
                snippet="Example snippet.",
                publisher="example.com",
                published_at=None,
                source_type="unknown",
                reliability="unknown",
                provider="fake",
            )
        ]


def build_runtime(tmp_path: Path) -> McpRuntime:
    vault = tmp_path / "vault"
    db = Database(tmp_path / "pir.sqlite3")
    db.initialize()
    indexer = Indexer(vault, db)
    retriever = Retriever(db)
    evidence = EvidenceService(
        vault,
        db,
        indexer,
        retriever,
        provider=FakeProvider(),
    )
    return McpRuntime(retriever=retriever, db=db, evidence=evidence)


def test_evidence_tools_and_write_scope(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("server.evidence.validate_public_url", lambda url: url)
    runtime = build_runtime(tmp_path)

    async def exercise() -> None:
        read_only = build_mcp_server(LocalBackend(runtime), scopes={"read"})
        async with Client(read_only) as client:
            tools = await client.list_tools()
            names = {tool.name for tool in tools.tools}
            assert "search_external_evidence" in names
            assert "fetch_external_source" in names
            assert "get_evidence_record" in names
            assert "save_research_reference" not in names
            assert "verify_evidence" not in names

        writable = build_mcp_server(LocalBackend(runtime), scopes={"read", "write"})
        async with Client(writable) as client:
            tools = await client.list_tools()
            names = {tool.name for tool in tools.tools}
            assert "save_research_reference" in names
            assert not any(
                "verify" in name or "approve" in name for name in names
            )

            search = await client.call_tool(
                "search_external_evidence",
                {"query": "example", "max_results": 3},
            )
            payload = json.loads(search.content[0].text)
            assert payload["count"] == 1
            assert payload["results"][0]["url"] == "https://example.com/source"

            saved = await client.call_tool(
                "save_research_reference",
                {
                    "url": "https://fastapi.tiangolo.com/advanced/events/",
                    "title": "FastAPI Lifespan",
                    "finding": "FastAPI supports lifespan context managers.",
                    "claim": "FastAPI supports lifespan context managers.",
                },
            )
            saved_payload = json.loads(saved.content[0].text)
            record_id = saved_payload["record_id"]

            fetched = await client.call_tool(
                "get_evidence_record",
                {"record_id": record_id},
            )
            record = json.loads(fetched.content[0].text)
            assert record["id"] == record_id
            assert record["domain"] == "08-Evidence"

    anyio.run(exercise)
