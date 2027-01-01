from __future__ import annotations

from pathlib import Path

from evaluations.runner import run_evaluation
from server.db import Database
from server.indexer import Indexer
from server.retrieval import Retriever

from .helpers import write_record


def test_run_evaluation_reports_hit(tmp_path: Path) -> None:
    vault = tmp_path / "vault"
    db = Database(tmp_path / "pir.sqlite3")
    db.initialize()
    write_record(
        vault / "00-Identity" / "profile.md",
        "identity-ahmad-core",
        title="Alex Career Profile",
        domain="00-Identity",
        record_type="profile",
        body="# Profile\n\nAlex wants to become a principal software engineer.",
    )
    Indexer(vault, db).rebuild()

    report = run_evaluation(
        Retriever(db),
        [
            {
                "id": "test-001",
                "query": "career principal engineer",
                "expected": ["identity-ahmad-core"],
                "intent": "identity",
            }
        ],
        limit=3,
        rerank=True,
        label="test",
    )

    assert report["metrics"]["tasks"] == 1
    assert report["metrics"]["hit_rate"] == 1.0
    assert report["metrics"]["mrr"] == 1.0
    assert report["tasks"][0]["returned"][0] == "identity-ahmad-core"
    assert report["tasks"][0]["rendered_chars"] > 0
    assert report["tasks"][0]["projected_context_chars"] > 0


def test_run_evaluation_reports_projected_context_reduction(tmp_path: Path) -> None:
    vault = tmp_path / "vault"
    db = Database(tmp_path / "pir.sqlite3")
    db.initialize()
    write_record(
        vault / "04-Projects" / "example.md",
        "project-example",
        title="Example Project Status",
        domain="04-Projects",
        record_type="project",
        body=(
            "# Example Project\n\n## Status\n\nActive project status.\n\n"
            "## Work log\n\n### 2026-12-24 — Work\n\n"
            + ("Details about completed work. " * 100)
        ),
    )
    Indexer(vault, db).rebuild()

    report = run_evaluation(
        Retriever(db),
        [
            {
                "id": "test-projection",
                "query": "Example Project status",
                "expected": ["project-example"],
                "intent": "projects",
            }
        ],
        limit=3,
        rerank=True,
        label="test-projection",
    )

    task = report["tasks"][0]
    assert task["returned"] == ["project-example"]
    assert task["projected_context_chars"] < task["context_chars"]
    assert (
        report["metrics"]["avg_projected_context_chars"]
        < report["metrics"]["avg_context_chars"]
    )


def test_run_evaluation_reports_negative_tasks(tmp_path: Path) -> None:
    vault = tmp_path / "vault"
    db = Database(tmp_path / "pir.sqlite3")
    db.initialize()
    write_record(
        vault / "00-Identity" / "profile.md",
        "identity-ahmad-core",
        title="Alex Career Profile",
        domain="00-Identity",
        record_type="profile",
        body="# Profile\n\nAlex wants to become a principal software engineer.",
    )
    Indexer(vault, db).rebuild()

    report = run_evaluation(
        Retriever(db),
        [
            {
                "id": "pos-001",
                "query": "principal engineer",
                "expected": ["identity-ahmad-core"],
                "intent": "identity",
            },
            {
                "id": "neg-001",
                "query": "lanjutkan",
                "expected": [],
                "intent": "followup",
            },
        ],
        limit=3,
        rerank=True,
        label="test-neg",
    )

    assert report["metrics"]["positive_tasks"] == 1
    assert report["metrics"]["negative_tasks"] == 1
    assert report["metrics"]["negative_clean_rate"] == 1.0
    assert report["metrics"]["false_injection_rate"] == 0.0
    assert report["tasks"][1]["hit"] is True
    assert report["tasks"][1]["returned"] == []
