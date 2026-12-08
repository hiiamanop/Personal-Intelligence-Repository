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
        title="Ahmad Career Profile",
        domain="00-Identity",
        record_type="profile",
        body="# Profile\n\nAhmad wants to become a principal software engineer.",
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
