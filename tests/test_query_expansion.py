from __future__ import annotations

from pathlib import Path

from server.db import Database
from server.indexer import Indexer
from server.retrieval import Retriever, tokenize

from .helpers import write_record


def test_tokenize_expands_indonesian_terms() -> None:
    tokens = tokenize("standar keputusan teknis")
    assert "standar" in tokens
    assert "standard" in tokens
    assert "keputusan" in tokens
    assert "decision" in tokens
    assert "technical" in tokens


def test_indonesian_query_retrieves_english_record(tmp_path: Path) -> None:
    vault = tmp_path / "vault"
    db = Database(tmp_path / "pir.sqlite3")
    db.initialize()
    write_record(
        vault / "10-Intellectual-Standards" / "decision.md",
        "standard-decision-quality",
        title="Decision Quality",
        domain="10-Intellectual-Standards",
        record_type="standard",
        body="# Decision Quality\n\nA good technical decision compares options and trade-offs.",
    )
    Indexer(vault, db).rebuild()

    hits = Retriever(db).search("standar keputusan teknis", limit=3)

    assert hits
    assert hits[0].id == "standard-decision-quality"
