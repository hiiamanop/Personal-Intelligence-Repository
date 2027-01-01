"""Filesystem watcher for the vault."""

from __future__ import annotations

import logging
from pathlib import Path

from watchdog.events import FileSystemEvent, FileSystemEventHandler
from watchdog.observers import Observer

from .indexer import Indexer

logger = logging.getLogger(__name__)


class VaultEventHandler(FileSystemEventHandler):
    def __init__(self, indexer: Indexer) -> None:
        self.indexer = indexer

    def on_created(self, event: FileSystemEvent) -> None:
        if not event.is_directory:
            self._index(Path(event.src_path))

    def on_modified(self, event: FileSystemEvent) -> None:
        if not event.is_directory:
            self._index(Path(event.src_path))

    def on_deleted(self, event: FileSystemEvent) -> None:
        if not event.is_directory:
            self._delete(Path(event.src_path))

    def on_moved(self, event: FileSystemEvent) -> None:
        if event.is_directory:
            return
        self._delete(Path(event.src_path))
        destination = getattr(event, "dest_path", None)
        if destination:
            self._index(Path(destination))

    def _index(self, path: Path) -> None:
        if path.suffix != ".md":
            return
        try:
            self.indexer.index_path(path)
        except Exception:
            logger.exception("failed to index %s", path)

    def _delete(self, path: Path) -> None:
        if path.suffix != ".md":
            return
        # os.replace can surface a delete event for a path that has already
        # been replaced. Re-index a live file instead of dropping its record.
        if path.exists():
            self._index(path)
            return
        try:
            self.indexer.delete_path(path)
        except Exception:
            logger.exception("failed to remove %s", path)


def start_watcher(indexer: Indexer, vault_path: Path) -> Observer:
    observer = Observer()
    observer.schedule(VaultEventHandler(indexer), str(vault_path), recursive=True)
    observer.start()
    logger.info("watching %s", vault_path)
    return observer
