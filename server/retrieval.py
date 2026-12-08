"""Task-aware retrieval over indexed records."""

from __future__ import annotations

import json
import re
import sqlite3
from typing import Iterable

from .db import Database
from .models import RetrievalHit
from .query_expansion import expand_tokens
from .ranking import Reranker

TOKEN_PATTERN = re.compile(r"[A-Za-z0-9_]+")


def tokenize(query: str) -> list[str]:
    base = [token.lower() for token in TOKEN_PATTERN.findall(query)]
    return expand_tokens(base)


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
    ) -> list[RetrievalHit]:
        tokens = tokenize(query)
        if not tokens:
            return self.recent(domains=domains, limit=limit, include_restricted=include_restricted)

        domains = domains or []
        sql = [
            "SELECT r.*, bm25(records_fts) AS rank",
            "FROM records_fts",
            "JOIN records r ON r.id = records_fts.record_id",
            "WHERE records_fts MATCH ?",
            "AND r.sensitivity != 'secret'",
        ]
        params: list[object] = [build_fts_query(tokens)]

        if not include_restricted:
            sql.append("AND r.sensitivity != 'restricted'")
        if domains:
            placeholders = ", ".join("?" for _ in domains)
            sql.append(f"AND r.domain IN ({placeholders})")
            params.extend(domains)

        candidate_limit = min(limit * 3, 50) if rerank else limit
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
                )
            hits = [self._row_to_hit(connection, row) for row in rows]
            if rerank:
                return Reranker().rerank(query, hits)[:limit]
            return hits

    def recent(
        self,
        domains: list[str] | None = None,
        limit: int = 10,
        include_restricted: bool = False,
    ) -> list[RetrievalHit]:
        with self.db.connect() as connection:
            return self._recent_with_connection(
                connection,
                domains=domains or [],
                limit=limit,
                include_restricted=include_restricted,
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
    ) -> list[RetrievalHit]:
        sql = ["SELECT * FROM records WHERE sensitivity != 'secret'"]
        params: list[object] = []
        if not include_restricted:
            sql.append("AND sensitivity != 'restricted'")
        if domains:
            placeholders = ", ".join("?" for _ in domains)
            sql.append(f"AND domain IN ({placeholders})")
            params.extend(domains)
        sql.append("ORDER BY updated DESC, title ASC LIMIT ?")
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
            sources=sources,
            related=related,
            tags=tags,
            updated=row["updated"],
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
