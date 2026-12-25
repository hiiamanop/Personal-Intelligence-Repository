"""Vault indexing and SQLite persistence."""

from __future__ import annotations

import json
import logging
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from .db import Database
from .models import VaultRecord
from .vault import VaultRecordError, iter_markdown_files, load_record, should_skip

logger = logging.getLogger(__name__)


@dataclass
class IndexStats:
    files_seen: int = 0
    indexed: int = 0
    unchanged: int = 0
    deleted: int = 0
    errors: list[str] = field(default_factory=list)


class Indexer:
    def __init__(self, vault_path: Path, db: Database) -> None:
        self.vault_path = Path(vault_path)
        self.db = db

    def rebuild(self) -> IndexStats:
        stats = IndexStats()
        files = iter_markdown_files(self.vault_path)
        stats.files_seen = len(files)

        with self.db.connect() as connection:
            connection.execute("DELETE FROM records_fts")
            connection.execute("DELETE FROM record_links")
            connection.execute("DELETE FROM record_tags")
            connection.execute("DELETE FROM records")

            seen_ids: set[str] = set()
            for path in files:
                self._index_into(connection, path, stats, seen_ids)

            self._set_last_indexed(connection)
            self._set_sync_stats(connection, stats)
            connection.commit()

        return stats

    def sync(self) -> IndexStats:
        stats = IndexStats()
        files = iter_markdown_files(self.vault_path)
        stats.files_seen = len(files)

        with self.db.connect() as connection:
            existing = {
                row["path"]: row
                for row in connection.execute(
                    "SELECT path, content_hash, id FROM records"
                )
            }
            seen_paths: set[str] = set()
            seen_ids: set[str] = set()

            for path in files:
                relative = self._relative(path)
                if relative is None:
                    continue
                seen_paths.add(relative)
                try:
                    record = load_record(path, self.vault_path)
                except VaultRecordError as exc:
                    stats.errors.append(f"{relative}: {exc}")
                    if relative in existing:
                        self._delete_by_path(connection, relative)
                        stats.deleted += 1
                    continue

                if record.id in seen_ids:
                    stats.errors.append(f"{relative}: duplicate id {record.id}")
                    if relative in existing:
                        self._delete_by_path(connection, relative)
                        stats.deleted += 1
                    continue
                seen_ids.add(record.id)

                old = existing.get(relative)
                if old and old["content_hash"] == record.content_hash:
                    stats.unchanged += 1
                    continue

                if old and old["id"] != record.id:
                    self._delete_by_path(connection, relative)

                self._upsert(connection, record)
                stats.indexed += 1

            for relative in sorted(existing):
                if relative not in seen_paths:
                    self._delete_by_path(connection, relative)
                    stats.deleted += 1

            self._set_last_indexed(connection)
            self._set_sync_stats(connection, stats)
            connection.commit()

        return stats

    def index_path(self, path: Path) -> bool:
        if not path.exists() or not path.is_file() or should_skip(path, self.vault_path):
            self.delete_path(path)
            return False

        relative = self._relative(path)
        if relative is None:
            return False

        try:
            record = load_record(path, self.vault_path)
        except VaultRecordError as exc:
            logger.warning("cannot index %s: %s", relative, exc)
            self.delete_path(path)
            return False

        with self.db.connect() as connection:
            existing = connection.execute(
                "SELECT id FROM records WHERE path = ?", (relative,)
            ).fetchone()
            if existing and existing["id"] != record.id:
                self._delete_by_path(connection, relative)
            self._upsert(connection, record)
            self._set_last_indexed(connection)
            connection.commit()

        return True

    def delete_path(self, path: Path) -> bool:
        relative = self._relative(path)
        if relative is None:
            return False

        with self.db.connect() as connection:
            deleted = self._delete_by_path(connection, relative)
            if deleted:
                self._set_last_indexed(connection)
                connection.commit()
        return deleted

    def _index_into(
        self,
        connection: sqlite3.Connection,
        path: Path,
        stats: IndexStats,
        seen_ids: set[str],
    ) -> None:
        relative = self._relative(path)
        if relative is None:
            return
        try:
            record = load_record(path, self.vault_path)
        except VaultRecordError as exc:
            stats.errors.append(f"{relative}: {exc}")
            return

        if record.id in seen_ids:
            stats.errors.append(f"{relative}: duplicate id {record.id}")
            return
        seen_ids.add(record.id)

        self._upsert(connection, record)
        stats.indexed += 1

    def _upsert(self, connection: sqlite3.Connection, record: VaultRecord) -> None:
        connection.execute(
            """
            INSERT INTO records (
                id, path, title, domain, record_type, confidence, verification,
                status, supersedes, superseded_by, sensitivity, created,
                created_by, created_at, updated, updated_by, updated_at,
                last_verified, review_after, version, content_hash, mtime_ns,
                size, body, sources_json, related_json, indexed_at
            ) VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now')
            )
            ON CONFLICT(id) DO UPDATE SET
                path = excluded.path,
                title = excluded.title,
                domain = excluded.domain,
                record_type = excluded.record_type,
                confidence = excluded.confidence,
                verification = excluded.verification,
                status = excluded.status,
                supersedes = excluded.supersedes,
                superseded_by = excluded.superseded_by,
                sensitivity = excluded.sensitivity,
                created = excluded.created,
                created_by = excluded.created_by,
                created_at = excluded.created_at,
                updated = excluded.updated,
                updated_by = excluded.updated_by,
                updated_at = excluded.updated_at,
                last_verified = excluded.last_verified,
                review_after = excluded.review_after,
                version = excluded.version,
                content_hash = excluded.content_hash,
                mtime_ns = excluded.mtime_ns,
                size = excluded.size,
                body = excluded.body,
                sources_json = excluded.sources_json,
                related_json = excluded.related_json,
                indexed_at = datetime('now')
            """,
            (
                record.id,
                record.path,
                record.title,
                record.domain,
                record.record_type,
                record.confidence,
                record.verification,
                record.status,
                record.supersedes,
                record.superseded_by,
                record.sensitivity,
                record.created.isoformat() if record.created else None,
                record.created_by,
                record.created_at.isoformat() if record.created_at else None,
                record.updated.isoformat() if record.updated else None,
                record.updated_by,
                record.updated_at.isoformat() if record.updated_at else None,
                record.last_verified.isoformat() if record.last_verified else None,
                record.review_after.isoformat() if record.review_after else None,
                record.version,
                record.content_hash,
                record.mtime_ns,
                record.size,
                record.body,
                json.dumps(record.sources),
                json.dumps(record.related),
            ),
        )

        connection.execute("DELETE FROM record_tags WHERE record_id = ?", (record.id,))
        connection.executemany(
            "INSERT OR IGNORE INTO record_tags(record_id, tag) VALUES (?, ?)",
            [(record.id, tag) for tag in record.tags],
        )

        connection.execute("DELETE FROM record_links WHERE from_id = ?", (record.id,))
        links = [(related_id, "related") for related_id in record.related]
        if record.supersedes:
            links.append((record.supersedes, "supersedes"))
        connection.executemany(
            "INSERT OR IGNORE INTO record_links(from_id, to_id, relation) VALUES (?, ?, ?)",
            [(record.id, to_id, relation) for to_id, relation in links],
        )

        connection.execute("DELETE FROM records_fts WHERE record_id = ?", (record.id,))
        connection.execute(
            "INSERT INTO records_fts(record_id, title, body, tags) VALUES (?, ?, ?, ?)",
            (record.id, record.title, record.body, " ".join(record.tags)),
        )

    def _delete_by_path(self, connection: sqlite3.Connection, relative: str) -> bool:
        row = connection.execute(
            "SELECT id FROM records WHERE path = ?", (relative,)
        ).fetchone()
        if not row:
            return False
        record_id = row["id"]
        connection.execute("DELETE FROM records WHERE id = ?", (record_id,))
        connection.execute("DELETE FROM records_fts WHERE record_id = ?", (record_id,))
        return True

    def _set_last_indexed(self, connection: sqlite3.Connection) -> None:
        connection.execute(
            "INSERT INTO index_meta(key, value) VALUES ('last_indexed_at', datetime('now')) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value"
        )

    def _set_sync_stats(
        self,
        connection: sqlite3.Connection,
        stats: IndexStats,
    ) -> None:
        errors: list[dict[str, str]] = []
        for item in stats.errors:
            path, _, message = item.partition(": ")
            errors.append(
                {
                    "path": path or "unknown",
                    "error": message or item,
                }
            )
        values = {
            "last_sync_at": datetime.now(timezone.utc).isoformat(),
            "last_sync_files_seen": str(stats.files_seen),
            "last_sync_indexed": str(stats.indexed),
            "last_sync_unchanged": str(stats.unchanged),
            "last_sync_deleted": str(stats.deleted),
            "last_sync_errors": json.dumps(errors, ensure_ascii=False),
        }
        connection.executemany(
            "INSERT INTO index_meta(key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            list(values.items()),
        )

    def _relative(self, path: Path) -> str | None:
        try:
            return path.resolve().relative_to(self.vault_path.resolve()).as_posix()
        except ValueError:
            return None
