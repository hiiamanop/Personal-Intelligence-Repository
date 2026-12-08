"""Local MCP backend backed by the core service objects."""

from __future__ import annotations

import json
from dataclasses import dataclass

from .db import Database
from .retrieval import Retriever


@dataclass
class McpRuntime:
    retriever: Retriever | None = None
    db: Database | None = None


class LocalBackend:
    def __init__(self, runtime: McpRuntime) -> None:
        self.runtime = runtime

    def search(
        self,
        query: str,
        domains: list[str],
        limit: int,
        include_restricted: bool,
        tool: str,
    ) -> list[dict]:
        retriever, db = self._objects()
        hits = retriever.search(
            query,
            domains=domains,
            limit=limit,
            include_restricted=include_restricted,
        )
        self._audit(
            db,
            tool,
            {
                "query": query,
                "domains": domains,
                "limit": limit,
                "include_restricted": include_restricted,
                "count": len(hits),
            },
        )
        return [hit.model_dump(mode="json") for hit in hits]

    def get_record(
        self,
        record_id: str,
        include_restricted: bool,
        tool: str,
    ) -> dict | None:
        retriever, db = self._objects()
        hit = retriever.get_record(record_id, include_restricted=include_restricted)
        self._audit(
            db,
            tool,
            {
                "record_id": record_id,
                "include_restricted": include_restricted,
                "found": hit is not None,
            },
        )
        return hit.model_dump(mode="json") if hit is not None else None

    def list_domain(self, domain: str, limit: int, tool: str) -> list[dict]:
        retriever, db = self._objects()
        hits = retriever.recent(domains=[domain], limit=limit, include_restricted=False)
        self._audit(
            db,
            tool,
            {"domain": domain, "limit": limit, "count": len(hits)},
        )
        return [hit.model_dump(mode="json") for hit in hits]

    def _objects(self) -> tuple[Retriever, Database]:
        if self.runtime.retriever is None or self.runtime.db is None:
            raise RuntimeError("PIR runtime is not initialized.")
        return self.runtime.retriever, self.runtime.db

    @staticmethod
    def _audit(db: Database, tool: str, details: dict) -> None:
        db.log_event(
            "mcp_tool",
            None,
            "agent",
            json.dumps({"tool": tool, **details}, ensure_ascii=False),
        )
