"""Local MCP backend backed by the core service objects."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .attribution import UNKNOWN_WRITER
from .capture import capture_inbox, capture_note, capture_status
from .db import Database
from .evidence import EvidenceService
from .indexer import Indexer
from .memory import MemoryService
from .models import (
    EvidenceReferenceRequest,
    EvidenceSearchRequest,
    FeedbackRequest,
    MemoryProposal,
)
from .projects import append_work_log, create_project
from .retrieval import Retriever


@dataclass
class McpRuntime:
    retriever: Retriever | None = None
    db: Database | None = None
    memory: MemoryService | None = None
    evidence: EvidenceService | None = None
    vault_path: Path | None = None
    indexer: Indexer | None = None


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

    def propose_memory(
        self, payload: dict[str, Any], tool: str, writer: str = UNKNOWN_WRITER
    ) -> dict[str, Any]:
        _, db = self._objects()
        memory = self._memory()
        candidate = memory.propose(MemoryProposal(**payload), writer=writer)
        self._audit(
            db,
            tool,
            {
                "candidate_id": candidate.id,
                "domain": candidate.domain,
                "status": candidate.status,
                "duplicate": candidate.duplicate,
                "writer": writer,
            },
        )
        return candidate.model_dump(mode="json")

    def submit_feedback(
        self, payload: dict[str, Any], tool: str, writer: str = UNKNOWN_WRITER
    ) -> dict[str, Any]:
        _, db = self._objects()
        memory = self._memory()
        candidate = memory.submit_feedback(FeedbackRequest(**payload), writer=writer)
        self._audit(
            db,
            tool,
            {
                "candidate_id": candidate.id,
                "domain": candidate.domain,
                "status": candidate.status,
                "writer": writer,
            },
        )
        return candidate.model_dump(mode="json")

    def list_candidates(
        self,
        status: str | None,
        limit: int,
        tool: str,
    ) -> list[dict[str, Any]]:
        _, db = self._objects()
        memory = self._memory()
        candidates = memory.list_candidates(status=status, limit=limit)
        self._audit(
            db,
            tool,
            {"status": status, "limit": limit, "count": len(candidates)},
        )
        return [candidate.model_dump(mode="json") for candidate in candidates]

    def get_history(
        self, limit: int, tool: str, include_restricted: bool = True
    ) -> list[dict[str, Any]]:
        _, db = self._objects()
        memory = self._memory()
        events = memory.history(
            limit=limit, include_restricted=include_restricted
        )
        self._audit(db, tool, {"limit": limit, "count": len(events)})
        return [event.model_dump(mode="json") for event in events]

    def search_evidence(
        self,
        query: str,
        max_results: int,
        include_local: bool,
        tool: str,
    ) -> dict[str, Any]:
        _, db = self._objects()
        evidence = self._evidence()
        response = evidence.search(
            EvidenceSearchRequest(
                query=query,
                max_results=max_results,
                include_local=include_local,
            )
        )
        self._audit(
            db,
            tool,
            {"query": query, "count": response.count, "errors": response.errors},
        )
        return response.model_dump(mode="json")

    def fetch_evidence(self, url: str, tool: str) -> dict[str, Any]:
        _, db = self._objects()
        evidence = self._evidence()
        response = evidence.fetch(url)
        self._audit(
            db,
            tool,
            {"url": url, "source_type": response.source_type, "truncated": response.truncated},
        )
        return response.model_dump(mode="json")

    def get_evidence_record(self, record_id: str, tool: str) -> dict[str, Any] | None:
        _, db = self._objects()
        evidence = self._evidence()
        hit = evidence.get_record(record_id)
        self._audit(db, tool, {"record_id": record_id, "found": hit is not None})
        return hit.model_dump(mode="json") if hit is not None else None

    def save_evidence(
        self, payload: dict[str, Any], tool: str, writer: str = UNKNOWN_WRITER
    ) -> dict[str, Any]:
        _, db = self._objects()
        evidence = self._evidence()
        result = evidence.save_reference(
            EvidenceReferenceRequest(**payload),
            writer=writer,
        )
        self._audit(
            db,
            tool,
            {
                "record_id": result.record_id,
                "source_type": result.source_type,
                "reliability": result.reliability,
                "writer": writer,
            },
        )
        return result.model_dump(mode="json")

    def create_project(
        self, payload: dict[str, Any], tool: str, writer: str = UNKNOWN_WRITER
    ) -> dict[str, Any]:
        _, db = self._objects()
        if self.runtime.vault_path is None or self.runtime.indexer is None:
            raise RuntimeError("PIR project runtime is not initialized.")
        result = create_project(
            self.runtime.vault_path,
            db,
            self.runtime.indexer,
            name=payload["name"],
            description=payload.get("description", ""),
            project_id=payload.get("project_id"),
            subfolder=bool(payload.get("subfolder", False)),
            repo=payload.get("repo"),
            actor="agent",
            writer=writer,
        )
        self._audit(
            db,
            tool,
            {
                "record_id": result.record_id,
                "path": result.path,
                "subfolder": result.subfolder,
                "writer": writer,
            },
        )
        return {
            "record_id": result.record_id,
            "path": result.path,
            "subfolder": result.subfolder,
            "dashboard_link": result.dashboard_link,
            "repo": result.repo,
        }

    def capture_note(
        self, payload: dict[str, Any], tool: str, writer: str = UNKNOWN_WRITER
    ) -> dict[str, Any]:
        _, db = self._objects()
        if self.runtime.vault_path is None or self.runtime.indexer is None:
            raise RuntimeError("PIR capture runtime is not initialized.")
        result = capture_note(
            self.runtime.vault_path,
            db,
            self.runtime.indexer,
            path=payload["path"],
            domain=payload.get("domain"),
            record_type=payload.get("record_type"),
            sensitivity=payload.get("sensitivity"),
            confidence=payload.get("confidence"),
            title=payload.get("title"),
            record_id=payload.get("record_id"),
            tags=payload.get("tags") or [],
            related=payload.get("related") or [],
            dry_run=bool(payload.get("dry_run", False)),
            actor="agent",
            writer=writer,
        )
        self._audit(
            db,
            tool,
            {
                "source": result.source,
                "record_id": result.record_id,
                "domain": result.domain,
                "record_type": result.record_type,
                "status": result.status,
                "writer": writer,
            },
        )
        return asdict(result)

    def capture_inbox(
        self, payload: dict[str, Any], tool: str, writer: str = UNKNOWN_WRITER
    ) -> dict[str, Any]:
        _, db = self._objects()
        if self.runtime.vault_path is None or self.runtime.indexer is None:
            raise RuntimeError("PIR capture runtime is not initialized.")
        result = capture_inbox(
            self.runtime.vault_path,
            db,
            self.runtime.indexer,
            domain=payload.get("domain"),
            record_type=payload.get("record_type"),
            sensitivity=payload.get("sensitivity"),
            confidence=payload.get("confidence"),
            tags=payload.get("tags") or [],
            related=payload.get("related") or [],
            min_age_seconds=int(payload.get("min_age_seconds", 0)),
            dry_run=bool(payload.get("dry_run", False)),
            actor="agent",
            writer=writer,
        )
        self._audit(
            db,
            tool,
            {
                "captured": len(result.captured),
                "failed": len(result.failed),
                "skipped": len(result.skipped),
                "writer": writer,
            },
        )
        return asdict(result)

    def capture_status(self, tool: str) -> dict[str, Any]:
        _, db = self._objects()
        if self.runtime.vault_path is None:
            raise RuntimeError("PIR capture runtime is not initialized.")
        result = capture_status(
            self.runtime.vault_path,
            db,
            indexer=self.runtime.indexer,
            refresh=False,
        )
        self._audit(
            db,
            tool,
            {
                "inbox_count": result["inbox_count"],
                "index_errors": len(result["index_errors"]),
            },
        )
        return result

    def append_work_log(
        self, payload: dict[str, Any], tool: str, writer: str = UNKNOWN_WRITER
    ) -> dict[str, Any]:
        _, db = self._objects()
        if self.runtime.vault_path is None or self.runtime.indexer is None:
            raise RuntimeError("PIR project runtime is not initialized.")
        result = append_work_log(
            self.runtime.vault_path,
            db,
            self.runtime.indexer,
            project=payload["project"],
            title=payload["title"],
            goal=payload["goal"],
            actions=payload["actions"],
            decisions=payload.get("decisions") or [],
            evidence=payload.get("evidence") or [],
            next_step=payload.get("next_step"),
            status=payload.get("status"),
            entry_date=payload.get("entry_date"),
            actor="agent",
            writer=writer,
        )
        self._audit(
            db,
            tool,
            {
                "record_id": result.record_id,
                "entry_date": result.entry_date,
                "title": result.title,
                "version": result.version,
                "writer": writer,
            },
        )
        return {
            "record_id": result.record_id,
            "path": result.path,
            "entry_date": result.entry_date,
            "title": result.title,
            "version": result.version,
            "dashboard_path": result.dashboard_path,
        }

    def _objects(self) -> tuple[Retriever, Database]:
        if self.runtime.retriever is None or self.runtime.db is None:
            raise RuntimeError("PIR runtime is not initialized.")
        return self.runtime.retriever, self.runtime.db

    def _memory(self) -> MemoryService:
        if self.runtime.memory is None:
            raise RuntimeError("PIR memory service is not initialized.")
        return self.runtime.memory

    def _evidence(self) -> EvidenceService:
        if self.runtime.evidence is None:
            raise RuntimeError("PIR evidence service is not initialized.")
        return self.runtime.evidence

    @staticmethod
    def _audit(db: Database, tool: str, details: dict) -> None:
        db.log_event(
            "mcp_tool",
            None,
            "agent",
            json.dumps({"tool": tool, **details}, ensure_ascii=False),
        )
