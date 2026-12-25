from __future__ import annotations

import json
from pathlib import Path

import pytest

from server.db import Database
from server.indexer import Indexer
from server.memory import (
    MemoryConflictError,
    MemoryNotFoundError,
    MemoryService,
    MemoryValidationError,
)
from server.models import FeedbackRequest, MemoryProposal
from server.retrieval import Retriever
from server.vault import parse_frontmatter_text

from .helpers import write_record


def make_memory(tmp_path: Path) -> tuple[MemoryService, Database, Indexer, Path]:
    vault = tmp_path / "vault"
    db = Database(tmp_path / "pir.sqlite3")
    db.initialize()
    indexer = Indexer(vault, db)
    return MemoryService(vault, db, indexer), db, indexer, vault


def proposal(
    title: str,
    content: str,
    domain: str = "03-Knowledge",
    record_type: str = "knowledge",
    confidence: str = "unverified",
    sensitivity: str = "private",
) -> MemoryProposal:
    return MemoryProposal(
        title=title,
        domain=domain,
        record_type=record_type,
        content=content,
        confidence=confidence,
        sensitivity=sensitivity,
        source="test",
    )


def test_propose_creates_pending_candidate_without_writing_vault(tmp_path: Path) -> None:
    memory, db, _, vault = make_memory(tmp_path)

    candidate = memory.propose(proposal("New Retrieval Note", "A new note about retrieval."))

    assert candidate.status == "pending"
    assert candidate.duplicate is False
    assert db.record_count() == 0
    assert not (vault / "03-Knowledge").exists()
    assert len(memory.list_candidates("pending")) == 1


def test_duplicate_pending_candidate_is_returned(tmp_path: Path) -> None:
    memory, _, _, _ = make_memory(tmp_path)
    first = memory.propose(proposal("Duplicate Note", "The same note."))
    second = memory.propose(proposal("Duplicate Note", "The same note."))

    assert second.id == first.id
    assert second.duplicate is True
    assert len(memory.list_candidates("pending")) == 1


def test_existing_record_duplicate_and_conflict(tmp_path: Path) -> None:
    memory, db, indexer, vault = make_memory(tmp_path)
    write_record(
        vault / "03-Knowledge" / "existing.md",
        "knowledge-existing",
        title="Existing Fact",
        body="# Existing\n\nThe system uses SQLite for storage.",
    )
    indexer.rebuild()

    duplicate = memory.propose(
        proposal("Existing Fact", "# Existing\n\nThe system uses SQLite for storage.")
    )
    assert duplicate.status == "duplicate"
    assert duplicate.duplicate is True
    assert duplicate.conflict_with == "knowledge-existing"

    conflict = memory.propose(
        proposal("Existing Fact", "# Existing\n\nThe system uses PostgreSQL for storage.")
    )
    assert conflict.status == "pending"
    assert conflict.conflict_with == "knowledge-existing"


def test_approve_writes_record_and_updates_candidate(tmp_path: Path) -> None:
    memory, db, indexer, vault = make_memory(tmp_path)
    candidate = memory.propose(
        proposal("Approved Note", "# Approved\n\nThis note is approved by the owner.")
    )

    result = memory.approve(candidate.id)

    assert result.record_id == "knowledge-approved-note"
    assert (vault / "03-Knowledge" / "knowledge-approved-note.md").exists()
    assert db.record_count() == 1
    assert memory.get_candidate(candidate.id).status == "consolidated"
    record = Retriever(db).get_record("knowledge-approved-note")
    assert record is not None
    assert record.confidence == "confirmed"


def test_reject_does_not_write_vault(tmp_path: Path) -> None:
    memory, db, _, vault = make_memory(tmp_path)
    candidate = memory.propose(proposal("Rejected Note", "This should not be stored."))

    rejected = memory.reject(candidate.id, reviewer_note="Not useful.")

    assert rejected.status == "rejected"
    assert db.record_count() == 0
    assert not (vault / "03-Knowledge").exists()


def test_conflict_with_confirmed_record_blocks_approval(tmp_path: Path) -> None:
    memory, _, indexer, vault = make_memory(tmp_path)
    write_record(
        vault / "03-Knowledge" / "existing.md",
        "knowledge-existing",
        title="Existing Fact",
        body="# Existing\n\nThe system uses SQLite for storage.",
    )
    indexer.rebuild()

    candidate = memory.propose(
        proposal("Existing Fact", "# Existing\n\nThe system uses PostgreSQL for storage.")
    )

    with pytest.raises(MemoryConflictError):
        memory.approve(candidate.id)
    assert not (vault / "03-Knowledge" / "knowledge-existing-fact.md").exists()


def test_supersede_retires_conflicting_record(tmp_path: Path) -> None:
    memory, db, indexer, vault = make_memory(tmp_path)
    write_record(
        vault / "03-Knowledge" / "existing.md",
        "knowledge-existing",
        title="Existing Fact",
        body="# Existing\n\nThe system uses SQLite for storage.",
    )
    indexer.rebuild()
    candidate = memory.propose(
        proposal(
            "Existing Fact",
            "# Existing\n\nThe system uses PostgreSQL for storage.",
        )
    )
    assert candidate.conflict_with == "knowledge-existing"

    result = memory.approve(
        candidate.id,
        reviewer_note="PostgreSQL is current.",
        supersede=True,
    )

    assert result.superseded == "knowledge-existing"
    assert result.confidence == "confirmed"
    retriever = Retriever(db)
    new_record = retriever.get_record(result.record_id)
    old_record = retriever.get_record("knowledge-existing")
    assert new_record is not None
    assert old_record is not None
    assert new_record.status == "active"
    assert new_record.supersedes == "knowledge-existing"
    assert old_record.status == "deprecated"
    assert old_record.superseded_by == result.record_id
    assert old_record.updated_by == "owner"
    assert old_record.updated_at is not None
    assert old_record.content.strip().endswith("The system uses SQLite for storage.")

    old_query = retriever.search("SQLite storage", fallback=False)
    assert "knowledge-existing" not in [hit.id for hit in old_query]
    hits = retriever.search("PostgreSQL storage", fallback=False)
    assert result.record_id in [hit.id for hit in hits]
    assert "knowledge-existing" not in [hit.id for hit in hits]

    old_data, _ = parse_frontmatter_text(
        (vault / "03-Knowledge" / "existing.md").read_text(encoding="utf-8")
    )
    new_data, _ = parse_frontmatter_text(
        (
            vault
            / "03-Knowledge"
            / f"{result.record_id}.md"
        ).read_text(encoding="utf-8")
    )
    assert old_data is not None and new_data is not None
    assert old_data["status"] == "deprecated"
    assert old_data["superseded_by"] == result.record_id
    assert old_data["version"] == 2
    assert new_data["supersedes"] == "knowledge-existing"

    with db.connect() as connection:
        link = connection.execute(
            "SELECT relation FROM record_links WHERE from_id = ? AND to_id = ?",
            (result.record_id, "knowledge-existing"),
        ).fetchone()
        old_events = connection.execute(
            "SELECT actor, details FROM audit_log WHERE event_type = 'memory_record_superseded'"
        ).fetchall()
        approved = connection.execute(
            "SELECT details FROM audit_log WHERE event_type = 'memory_candidate_approved'"
        ).fetchone()
    assert link is not None
    assert link["relation"] == "supersedes"
    assert len(old_events) == 1
    assert old_events[0]["actor"] == "owner"
    assert json.loads(old_events[0]["details"])["superseded_by"] == result.record_id
    assert json.loads(approved["details"])["supersedes"] == "knowledge-existing"


def test_supersede_requires_active_conflict(tmp_path: Path) -> None:
    memory, _, _, _ = make_memory(tmp_path)
    candidate = memory.propose(
        proposal("Unconflicted Note", "No existing record overlaps this.")
    )
    with pytest.raises(MemoryValidationError):
        memory.approve(candidate.id, supersede=True)


def test_retire_deprecates_record_and_hides_from_search(tmp_path: Path) -> None:
    memory, db, indexer, vault = make_memory(tmp_path)
    write_record(
        vault / "03-Knowledge" / "role.md",
        "knowledge-old-role",
        title="Old Role",
        body="# Old Role\n\nAhmad works as a junior engineer at Acme.",
    )
    indexer.rebuild()

    hit = memory.retire("knowledge-old-role", note="No longer true.")

    assert hit.status == "deprecated"
    assert hit.superseded_by is None
    retriever = Retriever(db)
    assert retriever.search("junior engineer Acme", fallback=False) == []
    stored = retriever.get_record("knowledge-old-role")
    assert stored is not None
    assert stored.status == "deprecated"
    data, _ = parse_frontmatter_text(
        (vault / "03-Knowledge" / "role.md").read_text(encoding="utf-8")
    )
    assert data is not None
    assert data["status"] == "deprecated"
    assert data["updated_by"] == "owner"
    assert data["updated_at"]
    assert data["version"] == 2

    with db.connect() as connection:
        event = connection.execute(
            "SELECT actor, details FROM audit_log WHERE event_type = 'memory_record_deprecated'"
        ).fetchone()
    assert event["actor"] == "owner"
    assert json.loads(event["details"])["note"] == "No longer true."

    with pytest.raises(MemoryValidationError):
        memory.retire("knowledge-old-role")
    with pytest.raises(MemoryNotFoundError):
        memory.retire("knowledge-does-not-exist")


def test_deprecated_record_does_not_conflict_with_new_candidate(tmp_path: Path) -> None:
    memory, db, indexer, vault = make_memory(tmp_path)
    write_record(
        vault / "03-Knowledge" / "retired.md",
        "knowledge-retired-storage",
        title="Storage Choice",
        body="# Storage\n\nThe system uses SQLite for storage.",
    )
    indexer.rebuild()
    memory.retire("knowledge-retired-storage", note="Replaced by PostgreSQL.")

    candidate = memory.propose(
        proposal(
            "Storage Choice",
            "# Storage\n\nThe system uses PostgreSQL for storage.",
        )
    )
    assert candidate.conflict_with is None
    result = memory.approve(candidate.id)
    assert result.superseded is None
    assert Retriever(db).get_record(result.record_id).status == "active"
    assert Retriever(db).get_record("knowledge-retired-storage").status == "deprecated"


def test_agent_cannot_self_confirm(tmp_path: Path) -> None:
    memory, _, _, _ = make_memory(tmp_path)
    candidate = memory.propose(
        proposal("Self Confirmed", "This should be capped.", confidence="confirmed")
    )
    assert candidate.confidence == "observed"


def test_restricted_record_is_written_to_restricted_area(tmp_path: Path) -> None:
    memory, db, _, vault = make_memory(tmp_path)
    candidate = memory.propose(
        proposal(
            "Restricted Note",
            "# Restricted\n\nA private detail.",
            domain="07-Memory",
            record_type="memory",
            sensitivity="restricted",
        )
    )

    result = memory.approve(candidate.id)
    path = vault / "07-Memory" / "restricted" / f"{result.record_id}.md"

    assert path.exists()
    assert (path.stat().st_mode & 0o077) == 0
    record = Retriever(db).get_record(result.record_id, include_restricted=True)
    assert record is not None
    assert record.sensitivity == "restricted"
    assert Retriever(db).search("private detail") == []


def test_feedback_becomes_pending_candidate(tmp_path: Path) -> None:
    memory, _, _, _ = make_memory(tmp_path)
    candidate = memory.submit_feedback(
        FeedbackRequest(text="Avoid long code comments.", source="test")
    )
    assert candidate.domain == "06-Feedback"
    assert candidate.record_type == "feedback"
    assert candidate.status == "pending"


def test_feedback_whitespace_is_rejected_and_short_text_gets_safe_title(tmp_path: Path) -> None:
    memory, db, _, _ = make_memory(tmp_path)
    with pytest.raises(MemoryValidationError):
        memory.submit_feedback(FeedbackRequest(text="  \n\t "))

    candidate = memory.submit_feedback(FeedbackRequest(text="ok"))
    assert candidate.title == "Feedback ok"
    assert candidate.content == "ok"
    assert len(memory.list_candidates("pending")) == 1


def test_secret_proposal_is_rejected(tmp_path: Path) -> None:
    memory, _, _, _ = make_memory(tmp_path)
    with pytest.raises(MemoryValidationError):
        memory.propose(
            proposal(
                "Secret Note",
                "Do not store this.",
                sensitivity="secret",
            )
        )


def test_memory_audit_does_not_store_candidate_content(tmp_path: Path) -> None:
    memory, db, _, _ = make_memory(tmp_path)
    marker = "distinctive private content marker 7f3a"
    memory.propose(proposal("Audit Content Check", f"# Audit\n\n{marker}"))

    with db.connect() as connection:
        details = " ".join(
            row["details"]
            for row in connection.execute("SELECT details FROM audit_log")
        )
    assert marker not in details
