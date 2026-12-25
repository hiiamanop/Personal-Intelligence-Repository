"""Task-aware retrieval over indexed records."""

from __future__ import annotations

import json
import sqlite3
from typing import Iterable

from .db import Database
from .models import RetrievalHit
from .provenance import AUTO_CONTEXT_ALLOWED_SQL
from .query_expansion import query_term_groups
from .relevance import (
    BODY_BM25_WEIGHT,
    TAGS_BM25_WEIGHT,
    TITLE_BM25_WEIGHT,
    rank_hits,
)


def tokenize(query: str) -> list[str]:
    tokens: list[str] = []
    for group in query_term_groups(query):
        tokens.extend(group)
    return list(dict.fromkeys(tokens))


def build_fts_query(tokens: Iterable[str]) -> str:
    return " OR ".join(f'"{token}"' for token in tokens)


class Retriever:
    def __init__(self, db: Database) -> None:
        self.db = db

    def search(
        self,
        query: str,
        domains: list[str] | None = None,
        limit: int = 10,
        include_restricted: bool = False,
        fallback: bool = True,
        rerank: bool = True,
        strict: bool = False,
    ) -> list[RetrievalHit]:
        groups = query_term_groups(query)
        domains = domains or []
        if not groups:
            if not fallback:
                return []
            return self.recent(
                domains=domains,
                limit=limit,
                include_restricted=include_restricted,
                strict=strict,
            )

        variants = [token for group in groups for token in group]
        sql = [
            "SELECT r.*, bm25(records_fts, 0.0, ?, ?, ?) AS rank",
            "FROM records_fts",
            "JOIN records r ON r.id = records_fts.record_id",
            "WHERE records_fts MATCH ?",
            "AND r.sensitivity != 'secret'",
            "AND r.status = 'active'",
        ]
        params: list[object] = [
            TITLE_BM25_WEIGHT,
            BODY_BM25_WEIGHT,
            TAGS_BM25_WEIGHT,
            build_fts_query(variants),
        ]

        if not include_restricted:
            sql.append("AND r.sensitivity != 'restricted'")
        if strict:
            sql.append(f"AND {AUTO_CONTEXT_ALLOWED_SQL}")
        if domains:
            placeholders = ", ".join("?" for _ in domains)
            sql.append(f"AND r.domain IN ({placeholders})")
            params.extend(domains)

        candidate_limit = min(max(limit * 4, 20), 50) if rerank else limit
        sql.append("ORDER BY rank ASC, r.updated DESC")
        sql.append("LIMIT ?")
        params.append(candidate_limit)

        with self.db.connect() as connection:
            rows = connection.execute(" ".join(sql), params).fetchall()
            if not rows:
                if not fallback:
                    return []
                return self._recent_with_connection(
                    connection,
                    domains=domains,
                    limit=limit,
                    include_restricted=include_restricted,
                    strict=strict,
                )
            hits = [self._row_to_hit(connection, row) for row in rows]
            if not rerank:
                return hits[:limit]
            frequencies = self._term_document_frequencies(
                connection,
                groups,
                include_restricted=include_restricted,
                strict=strict,
            )
            record_count = self._record_count(
                connection,
                include_restricted=include_restricted,
                strict=strict,
            )
            return rank_hits(
                query,
                groups,
                hits,
                frequencies,
                record_count,
                limit,
                strict=strict,
            )

    def _term_document_frequencies(
        self,
        connection: sqlite3.Connection,
        groups: list[tuple[str, ...]],
        include_restricted: bool,
        strict: bool,
    ) -> dict[tuple[str, ...], int]:
        sql = [
            "SELECT COUNT(*) AS count",
            "FROM records_fts",
            "JOIN records r ON r.id = records_fts.record_id",
            "WHERE records_fts MATCH ?",
            "AND r.sensitivity != 'secret'",
            "AND r.status = 'active'",
        ]
        if not include_restricted:
            sql.append("AND r.sensitivity != 'restricted'")
        if strict:
            sql.append(f"AND {AUTO_CONTEXT_ALLOWED_SQL}")
        query = " ".join(sql)
        frequencies: dict[tuple[str, ...], int] = {}
        for group in groups:
            row = connection.execute(query, (build_fts_query(group),)).fetchone()
            frequencies[group] = int(row["count"]) if row else 0
        return frequencies

    def _record_count(
        self,
        connection: sqlite3.Connection,
        include_restricted: bool,
        strict: bool,
    ) -> int:
        sql = [
            "SELECT COUNT(*) AS count FROM records r "
            "WHERE r.sensitivity != 'secret' AND r.status = 'active'"
        ]
        if not include_restricted:
            sql.append("AND r.sensitivity != 'restricted'")
        if strict:
            sql.append(f"AND {AUTO_CONTEXT_ALLOWED_SQL}")
        row = connection.execute(" ".join(sql)).fetchone()
        return int(row["count"]) if row else 0

    def recent(
        self,
        domains: list[str] | None = None,
        limit: int = 10,
        include_restricted: bool = False,
        strict: bool = False,
    ) -> list[RetrievalHit]:
        with self.db.connect() as connection:
            return self._recent_with_connection(
                connection,
                domains=domains or [],
                limit=limit,
                include_restricted=include_restricted,
                strict=strict,
            )

    def get_record(
        self, record_id: str, include_restricted: bool = False
    ) -> RetrievalHit | None:
        with self.db.connect() as connection:
            row = connection.execute(
                "SELECT * FROM records WHERE id = ?", (record_id,)
            ).fetchone()
            if not row:
                return None
            if row["sensitivity"] == "secret":
                return None
            if row["sensitivity"] == "restricted" and not include_restricted:
                return None
            return self._row_to_hit(connection, row)

    def _recent_with_connection(
        self,
        connection: sqlite3.Connection,
        domains: list[str],
        limit: int,
        include_restricted: bool,
        strict: bool = False,
    ) -> list[RetrievalHit]:
        sql = [
            "SELECT r.* FROM records r "
            "WHERE r.sensitivity != 'secret' AND r.status = 'active'"
        ]
        params: list[object] = []
        if not include_restricted:
            sql.append("AND r.sensitivity != 'restricted'")
        if strict:
            sql.append(f"AND {AUTO_CONTEXT_ALLOWED_SQL}")
        if domains:
            placeholders = ", ".join("?" for _ in domains)
            sql.append(f"AND r.domain IN ({placeholders})")
            params.extend(domains)
        sql.append("ORDER BY r.updated DESC, r.title ASC LIMIT ?")
        params.append(limit)
        rows = connection.execute(" ".join(sql), params).fetchall()
        return [self._row_to_hit(connection, row) for row in rows]

    def _row_to_hit(
        self, connection: sqlite3.Connection, row: sqlite3.Row
    ) -> RetrievalHit:
        tags = [
            tag_row["tag"]
            for tag_row in connection.execute(
                "SELECT tag FROM record_tags WHERE record_id = ? ORDER BY tag",
                (row["id"],),
            )
        ]
        sources = self._load_list(row["sources_json"])
        related = self._load_list(row["related_json"])
        return RetrievalHit(
            id=row["id"],
            title=row["title"],
            domain=row["domain"],
            record_type=row["record_type"],
            confidence=row["confidence"],
            sensitivity=row["sensitivity"],
            verification=row["verification"],
            status=row["status"],
            supersedes=row["supersedes"],
            superseded_by=row["superseded_by"],
            sources=sources,
            related=related,
            tags=tags,
            updated=row["updated"],
            created_by=row["created_by"],
            created_at=row["created_at"],
            updated_by=row["updated_by"],
            updated_at=row["updated_at"],
            path=row["path"],
            content=row["body"],
            score=float(row["rank"]) if "rank" in row.keys() and row["rank"] is not None else None,
        )

    @staticmethod
    def _load_list(raw: str | None) -> list[str]:
        if not raw:
            return []
        try:
            value = json.loads(raw)
        except json.JSONDecodeError:
            return []
        if not isinstance(value, list):
            return []
        return [item for item in value if isinstance(item, str)]
