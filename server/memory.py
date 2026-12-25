"""Memory candidate lifecycle, duplicate detection, and owner validation."""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
import secrets
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import yaml

from .attribution import (
    OWNER_WRITER,
    UNKNOWN_WRITER,
    normalize_timestamp,
    normalize_writer,
    utc_now,
    writer_role,
)
from .constants import CONFIDENCE_LEVELS, DOMAINS, RECORD_TYPES
from .db import Database
from .indexer import Indexer
from .models import FeedbackRequest, MemoryCandidate, MemoryHistoryEvent, MemoryProposal
from .retrieval import RetrievalHit, Retriever
from .vault import VaultRecordError, parse_frontmatter_text

ID_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SLUG_PATTERN = re.compile(r"[^a-z0-9]+")
STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "for",
    "from",
    "in",
    "is",
    "it",
    "its",
    "of",
    "on",
    "or",
    "that",
    "the",
    "this",
    "to",
    "was",
    "were",
    "with",
}


class MemoryError(Exception):
    """Base error for memory operations."""


class MemoryValidationError(MemoryError):
    """The proposal is invalid."""


class MemoryNotFoundError(MemoryError):
    """The candidate or record was not found."""


class MemoryConflictError(MemoryError):
    """The proposal conflicts with a confirmed record."""


@dataclass(frozen=True)
class ApprovalResult:
    record_id: str
    path: str
    confidence: str
    superseded: str | None = None


class MemoryService:
    def __init__(self, vault_path: Path, db: Database, indexer: Indexer) -> None:
        self.vault_path = Path(vault_path)
        self.db = db
        self.indexer = indexer

    def propose(
        self,
        proposal: MemoryProposal,
        actor: str = "agent",
        writer: str = UNKNOWN_WRITER,
    ) -> MemoryCandidate:
        self._validate_proposal(proposal)
        writer = normalize_writer(writer)

        normalized_title = self._normalize(proposal.title)
        normalized_content = self._normalize(proposal.content)
        content_hash = hashlib.sha256(normalized_content.encode("utf-8")).hexdigest()
        candidate_tokens = self._tokens(proposal.content)

        with self.db.connect() as connection:
            pending = connection.execute(
                "SELECT * FROM memory_candidates WHERE status = 'pending'"
            ).fetchall()
            for row in pending:
                if row["domain"] != proposal.domain:
                    continue
                if self._normalize(row["title"]) == normalized_title:
                    return self._from_row(row, duplicate=True)
                if self._content_hash(row["content"]) == content_hash:
                    return self._from_row(row, duplicate=True)

            records = connection.execute(
                "SELECT id, title, domain, confidence, body "
                "FROM records WHERE status = 'active'"
            ).fetchall()
            conflict_with: str | None = None
            duplicate_of: str | None = None
            for row in records:
                if row["domain"] != proposal.domain:
                    continue
                same_title = self._normalize(row["title"]) == normalized_title
                same_content = self._normalize(row["body"]) == normalized_content
                similarity = self._jaccard(candidate_tokens, self._tokens(row["body"]))
                if same_title and same_content:
                    duplicate_of = row["id"]
                    break
                if (same_title or similarity >= 0.5) and row["confidence"] in {
                    "confirmed",
                    "observed",
                }:
                    conflict_with = row["id"]
                    break

        confidence = proposal.confidence
        note = None
        if confidence == "confirmed":
            confidence = "observed"
            note = "Agent proposal downgraded from confirmed."

        if duplicate_of:
            status = "duplicate"
            conflict_with = duplicate_of
            note = f"Duplicate of existing record {duplicate_of}."
        elif conflict_with:
            status = "pending"
            note = note or f"Potential conflict with {conflict_with}."
        else:
            status = "pending"

        candidate_id = f"cand-{self._slug(proposal.title)}-{secrets.token_hex(3)}"
        proposed_at = utc_now()

        with self.db.connect() as connection:
            connection.execute(
                """
                INSERT INTO memory_candidates (
                    id, title, domain, record_type, content, confidence,
                    sensitivity, source, proposed_by, status, conflict_with,
                    proposed_at, reviewed_at, reviewer_note, related_json, tags_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, ?, ?)
                """,
                (
                    candidate_id,
                    proposal.title,
                    proposal.domain,
                    proposal.record_type,
                    proposal.content,
                    confidence,
                    proposal.sensitivity,
                    proposal.source,
                    writer,
                    status,
                    conflict_with,
                    proposed_at,
                    note,
                    json.dumps(proposal.related),
                    json.dumps(proposal.tags),
                ),
            )
            connection.commit()

        event = "memory_duplicate_detected" if duplicate_of else "memory_candidate_proposed"
        self._audit(
            event,
            candidate_id,
            actor,
            {
                "title": proposal.title,
                "domain": proposal.domain,
                "confidence": confidence,
                "sensitivity": proposal.sensitivity,
                "duplicate_of": duplicate_of,
                "conflict_with": conflict_with,
                "writer": writer,
            },
        )
        return self.get_candidate(candidate_id)

    def submit_feedback(
        self,
        request: FeedbackRequest,
        actor: str = "agent",
        writer: str = UNKNOWN_WRITER,
    ) -> MemoryCandidate:
        content = request.text.strip()
        if not content:
            raise MemoryValidationError("Feedback text is required.")
        first_line = " ".join(content.splitlines()[0].split())
        title = first_line[:80]
        if len(title) < 3:
            title = f"Feedback {title}".strip()[:80]
        proposal = MemoryProposal(
            title=title,
            domain="06-Feedback",
            record_type="feedback",
            content=content,
            confidence="observed",
            sensitivity=request.sensitivity,
            source=request.source,
        )
        return self.propose(proposal, actor=actor, writer=writer)

    def list_candidates(
        self,
        status: str | None = None,
        limit: int = 50,
    ) -> list[MemoryCandidate]:
        sql = "SELECT * FROM memory_candidates"
        params: list[Any] = []
        if status:
            sql += " WHERE status = ?"
            params.append(status)
        sql += " ORDER BY proposed_at DESC LIMIT ?"
        params.append(max(1, min(limit, 200)))
        with self.db.connect() as connection:
            rows = connection.execute(sql, params).fetchall()
        return [self._from_row(row) for row in rows]

    def get_candidate(self, candidate_id: str) -> MemoryCandidate:
        with self.db.connect() as connection:
            row = connection.execute(
                "SELECT * FROM memory_candidates WHERE id = ?", (candidate_id,)
            ).fetchone()
        if row is None:
            raise MemoryNotFoundError(f"Candidate not found: {candidate_id}")
        return self._from_row(row)

    def history(
        self, limit: int = 50, include_restricted: bool = True
    ) -> list[MemoryHistoryEvent]:
        sql = """
            SELECT id, event_type, record_id, actor, timestamp, details
            FROM audit_log
            WHERE event_type LIKE 'memory_%'
        """
        params: list[Any] = []
        if not include_restricted:
            sql += """
                AND (
                    record_id IS NULL
                    OR record_id NOT IN (
                        SELECT id FROM memory_candidates
                        WHERE sensitivity = 'restricted'
                    )
                )
            """
        sql += " ORDER BY id DESC LIMIT ?"
        params.append(max(1, min(limit, 200)))
        with self.db.connect() as connection:
            rows = connection.execute(sql, params).fetchall()
        return [
            MemoryHistoryEvent(
                id=row["id"],
                event_type=row["event_type"],
                record_id=row["record_id"],
                actor=row["actor"],
                timestamp=row["timestamp"],
                details=row["details"],
            )
            for row in rows
        ]

    def approve(
        self,
        candidate_id: str,
        confidence: str = "confirmed",
        record_id: str | None = None,
        reviewer_note: str = "",
        writer: str = OWNER_WRITER,
        supersede: bool = False,
    ) -> ApprovalResult:
        candidate = self.get_candidate(candidate_id)
        writer = normalize_writer(writer, default=OWNER_WRITER)
        if candidate.status != "pending":
            raise MemoryValidationError(
                f"Candidate {candidate_id} is not pending. Status is {candidate.status}."
            )
        if confidence not in CONFIDENCE_LEVELS:
            raise MemoryValidationError(f"Unknown confidence: {confidence}")

        existing = None
        if candidate.conflict_with:
            with self.db.connect() as connection:
                existing = connection.execute(
                    "SELECT id, confidence, status FROM records WHERE id = ?",
                    (candidate.conflict_with,),
                ).fetchone()
        target_id: str | None = None
        if supersede:
            if not candidate.conflict_with:
                raise MemoryValidationError(
                    "Candidate has no conflicting record to supersede."
                )
            if existing is None or existing["status"] != "active":
                raise MemoryValidationError(
                    "The conflicting record is no longer active: "
                    f"{candidate.conflict_with}"
                )
            target_id = candidate.conflict_with
        elif (
            existing is not None
            and existing["status"] == "active"
            and existing["confidence"] == "confirmed"
        ):
            raise MemoryConflictError(
                "Candidate conflicts with confirmed record "
                f"{existing['id']}. Resolve the conflict manually before approving."
            )

        final_id = record_id or self._record_id(candidate)
        if not ID_PATTERN.fullmatch(final_id):
            raise MemoryValidationError("Record id must be lowercase kebab case.")
        if final_id in self._existing_ids():
            raise MemoryValidationError(f"Record id already exists: {final_id}")

        if candidate.sensitivity == "restricted":
            if candidate.domain != "07-Memory":
                raise MemoryValidationError(
                    "Restricted records must use the 07-Memory domain."
                )
            path = self.vault_path / "07-Memory" / "restricted" / f"{final_id}.md"
        else:
            path = self.vault_path / candidate.domain / f"{final_id}.md"

        if path.exists():
            raise MemoryValidationError(f"Vault file already exists: {path}")

        path.parent.mkdir(parents=True, exist_ok=True)
        if candidate.sensitivity == "restricted":
            path.parent.chmod(0o700)

        today = date.today().isoformat()
        now = utc_now()
        created_by = normalize_writer(candidate.proposed_by, default=UNKNOWN_WRITER)
        created_at = normalize_timestamp(candidate.proposed_at) or now
        frontmatter = {
            "id": final_id,
            "title": candidate.title,
            "domain": candidate.domain,
            "record_type": candidate.record_type,
            "confidence": confidence,
            "verification": "verified-by-owner",
            "created": today,
            "created_by": created_by,
            "created_at": created_at,
            "updated": today,
            "updated_by": writer,
            "updated_at": now,
            "last_verified": today,
            "review_after": None,
            "sensitivity": candidate.sensitivity,
            "sources": [candidate.source] if candidate.source else [],
            "related": candidate.related,
            "tags": candidate.tags,
            "version": 1,
        }
        if target_id:
            frontmatter["supersedes"] = target_id
        text = (
            "---\n"
            + yaml.safe_dump(frontmatter, sort_keys=False, allow_unicode=True)
            + "---\n\n"
            + candidate.content.strip()
            + "\n"
        )

        temporary = path.with_name(path.name + ".tmp")
        temporary.write_text(text, encoding="utf-8")
        if candidate.sensitivity == "restricted":
            temporary.chmod(0o600)
        os.replace(temporary, path)

        try:
            indexed = self.indexer.index_path(path)
        except Exception:
            path.unlink(missing_ok=True)
            raise
        if not indexed:
            path.unlink(missing_ok=True)
            raise MemoryError("The approved record failed validation and was not indexed.")

        if target_id:
            try:
                self._mark_deprecated(
                    target_id,
                    superseded_by=final_id,
                    note=reviewer_note,
                    writer=writer,
                    event_type="memory_record_superseded",
                )
            except Exception:
                path.unlink(missing_ok=True)
                with contextlib.suppress(Exception):
                    self.indexer.delete_path(path)
                raise

        reviewed_at = utc_now()
        with self.db.connect() as connection:
            connection.execute(
                """
                UPDATE memory_candidates
                SET status = 'consolidated', reviewed_at = ?, reviewer_note = ?
                WHERE id = ?
                """,
                (reviewed_at, reviewer_note or "Approved by owner.", candidate_id),
            )
            connection.commit()

        self._audit(
            "memory_candidate_approved",
            candidate_id,
            "owner",
            {
                "record_id": final_id,
                "path": path.relative_to(self.vault_path).as_posix(),
                "confidence": confidence,
                "reviewer_note": reviewer_note,
                "writer": writer,
                "supersedes": target_id,
            },
        )
        return ApprovalResult(
            record_id=final_id,
            path=path.relative_to(self.vault_path).as_posix(),
            confidence=confidence,
            superseded=target_id,
        )

    def retire(
        self,
        record_id: str,
        note: str = "",
        writer: str = OWNER_WRITER,
    ) -> RetrievalHit:
        return self._mark_deprecated(
            record_id,
            superseded_by=None,
            note=note,
            writer=writer,
            event_type="memory_record_deprecated",
        )

    def _mark_deprecated(
        self,
        record_id: str,
        superseded_by: str | None,
        note: str,
        writer: str,
        event_type: str,
    ) -> RetrievalHit:
        writer = normalize_writer(writer, default=OWNER_WRITER)
        with self.db.connect() as connection:
            row = connection.execute(
                "SELECT path, status FROM records WHERE id = ?", (record_id,)
            ).fetchone()
        if not row:
            raise MemoryNotFoundError(f"Record not found: {record_id}")
        if row["status"] == "deprecated":
            raise MemoryValidationError(f"Record is already deprecated: {record_id}")
        path = (self.vault_path / row["path"]).resolve()
        if not path.is_relative_to(self.vault_path.resolve()):
            raise MemoryValidationError(f"Record path escapes the vault: {record_id}")
        if not path.is_file():
            raise MemoryValidationError(f"Record file not found: {record_id}")
        original = path.read_text(encoding="utf-8")
        try:
            data, body = parse_frontmatter_text(original)
        except VaultRecordError as exc:
            raise MemoryValidationError(str(exc)) from exc
        if not isinstance(data, dict):
            raise MemoryValidationError("Record has no valid frontmatter.")
        today = date.today().isoformat()
        now = utc_now()
        version = int(data.get("version", 1) or 1) + 1
        data.update(
            {
                "status": "deprecated",
                "updated": today,
                "updated_by": writer,
                "updated_at": now,
                "version": version,
            }
        )
        if superseded_by:
            data["superseded_by"] = superseded_by
        text = (
            "---\n"
            + yaml.safe_dump(data, sort_keys=False, allow_unicode=True)
            + "---\n\n"
            + body.rstrip()
            + "\n"
        )
        temporary = path.with_name(path.name + ".tmp")
        mode = path.stat().st_mode & 0o777
        temporary.write_text(text, encoding="utf-8")
        temporary.chmod(mode)
        os.replace(temporary, path)
        try:
            indexed = self.indexer.index_path(path)
        except Exception:
            path.write_text(original, encoding="utf-8")
            with contextlib.suppress(Exception):
                self.indexer.index_path(path)
            raise
        if not indexed:
            path.write_text(original, encoding="utf-8")
            with contextlib.suppress(Exception):
                self.indexer.index_path(path)
            raise MemoryError(
                "The deprecated record failed validation and was not indexed."
            )
        self._audit(
            event_type,
            record_id,
            writer_role(writer),
            {
                "path": row["path"],
                "version": version,
                "note": note,
                "superseded_by": superseded_by,
                "writer": writer,
            },
        )
        hit = Retriever(self.db).get_record(record_id, include_restricted=True)
        if hit is None:
            raise MemoryError("The deprecated record could not be read back.")
        return hit

    def reject(self, candidate_id: str, reviewer_note: str = "") -> MemoryCandidate:
        candidate = self.get_candidate(candidate_id)
        if candidate.status != "pending":
            raise MemoryValidationError(
                f"Candidate {candidate_id} is not pending. Status is {candidate.status}."
            )
        reviewed_at = utc_now()
        with self.db.connect() as connection:
            connection.execute(
                """
                UPDATE memory_candidates
                SET status = 'rejected', reviewed_at = ?, reviewer_note = ?
                WHERE id = ?
                """,
                (reviewed_at, reviewer_note or "Rejected by owner.", candidate_id),
            )
            connection.commit()
        self._audit(
            "memory_candidate_rejected",
            candidate_id,
            "owner",
            {"reviewer_note": reviewer_note},
        )
        return self.get_candidate(candidate_id)

    def _validate_proposal(self, proposal: MemoryProposal) -> None:
        if proposal.domain not in DOMAINS:
            raise MemoryValidationError(f"Unknown domain: {proposal.domain}")
        if proposal.record_type not in RECORD_TYPES:
            raise MemoryValidationError(f"Unknown record_type: {proposal.record_type}")
        if proposal.sensitivity == "secret":
            raise MemoryValidationError("Secret records cannot be proposed.")
        if proposal.sensitivity == "restricted" and proposal.domain != "07-Memory":
            raise MemoryValidationError(
                "Restricted records must use the 07-Memory domain."
            )

    def _from_row(self, row: Any, duplicate: bool = False) -> MemoryCandidate:
        return MemoryCandidate(
            id=row["id"],
            title=row["title"],
            domain=row["domain"],
            record_type=row["record_type"],
            content=row["content"],
            confidence=row["confidence"],
            sensitivity=row["sensitivity"],
            source=row["source"],
            proposed_by=row["proposed_by"],
            status=row["status"],
            conflict_with=row["conflict_with"],
            proposed_at=row["proposed_at"],
            reviewed_at=row["reviewed_at"],
            reviewer_note=row["reviewer_note"],
            related=self._load_json_list(row["related_json"]),
            tags=self._load_json_list(row["tags_json"]),
            duplicate=duplicate or row["status"] == "duplicate",
        )

    def _record_id(self, candidate: MemoryCandidate) -> str:
        base = self._slug(candidate.title)
        prefix = f"{candidate.record_type}-"
        if not base.startswith(prefix):
            base = prefix + base
        return base[:80].strip("-")

    def _existing_ids(self) -> set[str]:
        with self.db.connect() as connection:
            return {
                row["id"] for row in connection.execute("SELECT id FROM records")
            }

    def _audit(
        self,
        event_type: str,
        candidate_id: str,
        actor: str,
        details: dict[str, Any],
    ) -> None:
        self.db.log_event(
            event_type,
            candidate_id,
            actor,
            json.dumps(details, ensure_ascii=False),
        )

    @staticmethod
    def _normalize(text: str) -> str:
        return " ".join(text.lower().split())

    @staticmethod
    def _content_hash(text: str) -> str:
        return hashlib.sha256(" ".join(text.lower().split()).encode("utf-8")).hexdigest()

    @staticmethod
    def _tokens(text: str) -> set[str]:
        words = re.findall(r"[a-z0-9_]+", text.lower())
        return {word for word in words if word not in STOPWORDS}

    @staticmethod
    def _jaccard(left: set[str], right: set[str]) -> float:
        if not left or not right:
            return 0.0
        return len(left & right) / len(left | right)

    @staticmethod
    def _load_json_list(raw: str | None) -> list[str]:
        if not raw:
            return []
        try:
            value = json.loads(raw)
        except json.JSONDecodeError:
            return []
        if not isinstance(value, list):
            return []
        return [item for item in value if isinstance(item, str)]

    @staticmethod
    def _slug(text: str) -> str:
        slug = SLUG_PATTERN.sub("-", text.lower()).strip("-")
        return (slug or "memory")[:60].strip("-")
