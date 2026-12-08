from __future__ import annotations

from pathlib import Path

from server.db import Database
from server.indexer import Indexer
from server.retrieval import Retriever

from .helpers import write_record


def make_indexer(tmp_path: Path) -> tuple[Indexer, Database, Path]:
    vault = tmp_path / "vault"
    db = Database(tmp_path / "pir.sqlite3")
    db.initialize()
    return Indexer(vault, db), db, vault


def test_rebuild_indexes_records(tmp_path: Path) -> None:
    indexer, db, vault = make_indexer(tmp_path)
    write_record(
        vault / "03-Knowledge" / "example.md",
        "example-record",
        title="Example Retrieval Record",
        body="# Example\n\nThis record explains principal engineer retrieval.",
        tags=["example", "retrieval"],
    )

    stats = indexer.rebuild()

    assert stats.files_seen == 1
    assert stats.indexed == 1
    assert stats.errors == []
    assert db.record_count() == 1

    hits = Retriever(db).search("principal engineer")
    assert hits
    assert hits[0].id == "example-record"
    assert hits[0].path == "03-Knowledge/example.md"
    assert hits[0].sources == ["conversation:2026-12-08"]


def test_sync_updates_and_deletes(tmp_path: Path) -> None:
    indexer, db, vault = make_indexer(tmp_path)
    path = write_record(vault / "03-Knowledge" / "example.md", "example-record")
    indexer.rebuild()

    path.write_text(
        "---\n"
        "id: example-record\n"
        "title: Updated Record\n"
        "domain: 03-Knowledge\n"
        "record_type: knowledge\n"
        "confidence: confirmed\n"
        "verification: verified-by-owner\n"
        "created: 2026-12-08\n"
        "updated: 2026-12-08\n"
        "last_verified: 2026-12-08\n"
        "review_after: null\n"
        "sensitivity: private\n"
        "sources: []\n"
        "related: []\n"
        "tags: []\n"
        "version: 1\n"
        "---\n\n# Updated\n\nNew body about indexing.\n",
        encoding="utf-8",
    )

    stats = indexer.sync()
    assert stats.indexed == 1
    assert stats.unchanged == 0
    assert db.record_count() == 1
    assert Retriever(db).get_record("example-record").title == "Updated Record"

    path.unlink()
    stats = indexer.sync()
    assert stats.deleted == 1
    assert db.record_count() == 0


def test_index_path_and_delete_path(tmp_path: Path) -> None:
    indexer, db, vault = make_indexer(tmp_path)
    path = write_record(vault / "03-Knowledge" / "example.md", "example-record")

    assert indexer.index_path(path) is True
    assert db.record_count() == 1
    assert indexer.delete_path(path) is True
    assert db.record_count() == 0


def test_invalid_record_is_skipped(tmp_path: Path) -> None:
    indexer, db, vault = make_indexer(tmp_path)
    path = vault / "03-Knowledge" / "invalid.md"
    path.parent.mkdir(parents=True)
    path.write_text("---\nid: invalid\n---\n\n# Invalid\n", encoding="utf-8")

    stats = indexer.rebuild()

    assert stats.errors
    assert db.record_count() == 0


def test_restricted_records_are_excluded_by_default(tmp_path: Path) -> None:
    indexer, db, vault = make_indexer(tmp_path)
    write_record(
        vault / "07-Memory" / "restricted" / "private.md",
        "restricted-record",
        title="Restricted Record",
        domain="07-Memory",
        record_type="memory",
        sensitivity="restricted",
        body="# Restricted\n\nA private detail about a confidential project.",
    )
    indexer.rebuild()

    assert Retriever(db).search("confidential") == []
    hits = Retriever(db).search("confidential", include_restricted=True)
    assert len(hits) == 1
    assert hits[0].sensitivity == "restricted"
