from __future__ import annotations

from pathlib import Path


def record_frontmatter(
    record_id: str,
    title: str = "Example Record",
    domain: str = "03-Knowledge",
    record_type: str = "knowledge",
    confidence: str = "confirmed",
    sensitivity: str = "private",
    related: list[str] | None = None,
    tags: list[str] | None = None,
    verification: str = "verified-by-owner",
) -> str:
    related_yaml = "[]" if not related else "[" + ", ".join(related) + "]"
    tags_yaml = "[]" if not tags else "[" + ", ".join(tags) + "]"
    return "\n".join(
        [
            f"id: {record_id}",
            f"title: {title}",
            f"domain: {domain}",
            f"record_type: {record_type}",
            f"confidence: {confidence}",
            f"verification: {verification}",
            "created: 2026-12-08",
            "updated: 2026-12-08",
            "last_verified: 2026-12-08",
            "review_after: null",
            f"sensitivity: {sensitivity}",
            "sources: [conversation:2026-12-08]",
            f"related: {related_yaml}",
            f"tags: {tags_yaml}",
            "version: 1",
        ]
    )


def write_record(
    path: Path,
    record_id: str,
    title: str = "Example Record",
    domain: str = "03-Knowledge",
    record_type: str = "knowledge",
    confidence: str = "confirmed",
    sensitivity: str = "private",
    body: str = "# Example\n\nExample body about retrieval and indexing.",
    related: list[str] | None = None,
    tags: list[str] | None = None,
    verification: str = "verified-by-owner",
) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    frontmatter = record_frontmatter(
        record_id=record_id,
        title=title,
        domain=domain,
        record_type=record_type,
        confidence=confidence,
        sensitivity=sensitivity,
        related=related,
        tags=tags,
        verification=verification,
    )
    path.write_text(f"---\n{frontmatter}\n---\n\n{body}", encoding="utf-8")
    return path
