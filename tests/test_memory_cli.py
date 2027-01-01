from __future__ import annotations

import json
from argparse import Namespace
from pathlib import Path

import pytest

from server.cli import command_memory, command_memory_review
from server.config import Settings
from server.db import Database
from server.indexer import Indexer
from server.memory import MemoryService
from server.models import MemoryProposal
from server.retrieval import Retriever
from server.vault import parse_frontmatter_text

from .helpers import write_record


def setup_conflict(
    tmp_path: Path,
) -> tuple[Settings, MemoryService, Database, Path, str]:
    vault = tmp_path / "vault"
    db = Database(tmp_path / "pir.sqlite3")
    db.initialize()
    indexer = Indexer(vault, db)
    memory = MemoryService(vault, db, indexer)
    write_record(
        vault / "03-Knowledge" / "existing.md",
        "knowledge-existing",
        title="Existing Fact",
        body="# Existing\n\nThe system uses SQLite for storage.",
    )
    indexer.rebuild()
    candidate = memory.propose(
        MemoryProposal(
            title="Existing Fact",
            domain="03-Knowledge",
            record_type="knowledge",
            content="# Existing\n\nThe system uses PostgreSQL for storage.",
            source="test",
        )
    )
    settings = Settings(
        vault_path=vault,
        db_path=tmp_path / "pir.sqlite3",
        watcher_enabled=False,
        api_token="test-token",
        search_provider="none",
        evidence_auto_verify=False,
    )
    return settings, memory, db, vault, candidate.id


def test_cli_memory_approve_with_supersede(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    settings, _, db, _, candidate_id = setup_conflict(tmp_path)

    code = command_memory(
        Namespace(
            memory_command="approve",
            candidate_id=candidate_id,
            confidence="confirmed",
            record_id=None,
            note="PostgreSQL replaced SQLite.",
            supersede=True,
        ),
        settings,
    )
    payload = json.loads(capsys.readouterr().out)

    assert code == 0
    assert payload["superseded"] == "knowledge-existing"
    new_id = payload["record_id"]
    retriever = Retriever(db)
    old = retriever.get_record("knowledge-existing")
    new = retriever.get_record(new_id)
    assert old is not None and old.status == "deprecated"
    assert old.superseded_by == new_id
    assert new is not None and new.supersedes == "knowledge-existing"


def test_cli_memory_retire(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    vault = tmp_path / "vault"
    db = Database(tmp_path / "pir.sqlite3")
    db.initialize()
    indexer = Indexer(vault, db)
    write_record(
        vault / "03-Knowledge" / "stale.md",
        "knowledge-stale",
        title="Stale Fact",
        body="# Stale\n\nThis is no longer true.",
    )
    indexer.rebuild()
    settings = Settings(
        vault_path=vault,
        db_path=tmp_path / "pir.sqlite3",
        watcher_enabled=False,
        api_token="test-token",
        search_provider="none",
        evidence_auto_verify=False,
    )

    code = command_memory(
        Namespace(
            memory_command="retire",
            record_id="knowledge-stale",
            note="No longer true.",
        ),
        settings,
    )
    payload = json.loads(capsys.readouterr().out)

    assert code == 0
    assert payload["id"] == "knowledge-stale"
    assert payload["status"] == "deprecated"
    assert payload["updated_by"] == "owner"


def test_interactive_review_shows_conflict_side_by_side_and_supersedes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    settings, _, db, vault, candidate_id = setup_conflict(tmp_path)
    answers = iter(["a", "", "", "PostgreSQL is current.", "y"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(answers))
    monkeypatch.setattr("sys.stdin.isatty", lambda: True)

    code = command_memory_review(settings, limit=10)
    output = capsys.readouterr().out

    assert code == 0
    assert "Current approved record in conflict | knowledge-existing" in output
    assert "The system uses SQLite for storage." in output
    assert f"Candidate | {candidate_id}" in output
    assert "The system uses PostgreSQL for storage." in output
    assert "superseded knowledge-existing" in output

    retriever = Retriever(db)
    old = retriever.get_record("knowledge-existing")
    new = retriever.get_record("knowledge-existing-fact")
    assert old is not None and old.status == "deprecated"
    assert old.superseded_by == "knowledge-existing-fact"
    assert new is not None and new.status == "active"
    assert new.supersedes == "knowledge-existing"
    old_data, _ = parse_frontmatter_text(
        (vault / "03-Knowledge" / "existing.md").read_text(encoding="utf-8")
    )
    assert old_data is not None
    assert old_data["status"] == "deprecated"

    with db.connect() as connection:
        events = {
            row["event_type"]
            for row in connection.execute("SELECT event_type FROM audit_log")
        }
    assert {"memory_candidate_approved", "memory_record_superseded"} <= events
