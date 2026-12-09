from __future__ import annotations

import time
from pathlib import Path
from types import SimpleNamespace

from server.db import Database
from server.indexer import Indexer
from server.retrieval import Retriever
from server.watcher import VaultEventHandler, start_watcher

from .helpers import write_record


def wait_for(predicate, timeout: float = 5.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if predicate():
            return True
        time.sleep(0.1)
    return predicate()


def test_watcher_indexes_create_update_delete(tmp_path: Path) -> None:
    vault = tmp_path / "vault"
    vault.mkdir()
    db = Database(tmp_path / "pir.sqlite3")
    db.initialize()
    indexer = Indexer(vault, db)
    observer = start_watcher(indexer, vault)

    try:
        path = write_record(
            vault / "03-Knowledge" / "example.md",
            "example-record",
            title="Watcher Record",
            body="# Watcher\n\nInitial body.",
        )
        assert wait_for(lambda: db.record_count() == 1)
        assert Retriever(db).get_record("example-record").title == "Watcher Record"

        path.write_text(
            path.read_text(encoding="utf-8").replace("Watcher Record", "Updated Watcher Record"),
            encoding="utf-8",
        )
        assert wait_for(
            lambda: Retriever(db).get_record("example-record").title == "Updated Watcher Record"
        )

        path.unlink()
        assert wait_for(lambda: db.record_count() == 0)
    finally:
        observer.stop()
        observer.join(timeout=5)


def test_watcher_keeps_a_record_when_delete_event_hits_a_live_file(
    tmp_path: Path,
) -> None:
    vault = tmp_path / "vault"
    vault.mkdir()
    db = Database(tmp_path / "pir.sqlite3")
    db.initialize()
    indexer = Indexer(vault, db)
    path = write_record(
        vault / "03-Knowledge" / "example.md",
        "example-record",
        title="Live Record",
        body="# Live\n\nThe file still exists.",
    )
    indexer.index_path(path)

    handler = VaultEventHandler(indexer)
    handler.on_deleted(SimpleNamespace(is_directory=False, src_path=str(path)))

    record = Retriever(db).get_record("example-record")
    assert record is not None
    assert record.title == "Live Record"
