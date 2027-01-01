"""Deterministic section-aware projection for default context views."""

from __future__ import annotations

import re
from typing import Any

from .query_expansion import query_term_groups
from .ranking import tokens as rank_tokens

MAX_WORKLOG_CHARS = 900
MAX_WORKLOG_ENTRIES = 2
PROJECTION_VERSION = "section-aware-work-log-v1"

_WORKLOG_HEADING = re.compile(r"(?m)^##\s+Work log\s*$", re.IGNORECASE)
_SECTION_HEADING = re.compile(r"(?m)^##\s+.+$")
_HISTORY_INTENT = re.compile(
    r"\b(?:"
    r"work\s*log|worklog|session|history|what\s+did|what\s+changed|"
    r"recent\s+changes?|last\s+(?:change|session|update)|"
    r"when\s+(?:was|did|were|has)|implemented|fixed|shipped|deployed|"
    r"released|introduced|retired|pull\s+request|commit|milestone|"
    r"riwayat|catatan\s+kerja|sesi|apa\s+yang\s+dikerjakan|perubahan\s+terakhir"
    r")\b",
    re.IGNORECASE,
)


def has_history_intent(query: str) -> bool:
    return bool(_HISTORY_INTENT.search(query))


def _split_worklog(content: str) -> tuple[str, str, str] | None:
    match = _WORKLOG_HEADING.search(content)
    if match is None:
        return None
    after_start = match.end()
    next_section = _SECTION_HEADING.search(content, after_start)
    end = next_section.start() if next_section is not None else len(content)
    before = content[: match.start()].rstrip()
    section = content[match.start() : end].strip()
    after = content[end:].strip()
    return before, section, after


def _split_entries(section: str) -> list[str]:
    lines = section.splitlines()
    entries: list[str] = []
    current: list[str] | None = None
    for line in lines[1:]:
        if line.startswith("### "):
            if current is not None:
                entries.append("\n".join(current).strip())
            current = [line]
        elif current is not None:
            current.append(line)
    if current is not None:
        entries.append("\n".join(current).strip())
    return [entry for entry in entries if entry.strip()]


def _entry_score(entry: str, groups: list[tuple[str, ...]]) -> tuple[int, int]:
    entry_tokens = rank_tokens(entry)
    heading = entry.splitlines()[0] if entry else ""
    heading_tokens = rank_tokens(heading)
    matched = 0
    heading_matched = 0
    for group in groups:
        variants = set(group)
        if variants & entry_tokens:
            matched += 1
        if variants & heading_tokens:
            heading_matched += 1
    return matched + heading_matched, heading_matched


def _clip(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    if limit <= 3:
        return text[:limit]
    clipped = text[: limit - 3].rstrip()
    space = clipped.rfind(" ")
    if space > limit * 0.6:
        clipped = clipped[:space]
    return clipped.rstrip() + "..."


def _join_sections(before: str, worklog: str, after: str) -> str:
    parts = [part for part in (before, worklog, after) if part]
    return "\n\n".join(parts).strip() + "\n"


def content_without_worklog(content: str) -> str | None:
    """Return the record body without its Work log section, or None if absent."""
    split = _split_worklog(content)
    if split is None:
        return None
    before, _, after = split
    return _join_sections(before, "", after)


def project_record_content(
    content: str,
    query: str,
    *,
    max_worklog_chars: int = MAX_WORKLOG_CHARS,
    max_worklog_entries: int = MAX_WORKLOG_ENTRIES,
) -> str:
    split = _split_worklog(content)
    if split is None:
        return content
    before, section, after = split

    if not has_history_intent(query):
        marker = (
            "## Work log\n"
            f"_Work log omitted from projected context ({len(section)} characters). "
            "Use get_knowledge_record with the record id for the full record._"
        )
        return _join_sections(before, marker, after)

    entries = _split_entries(section)
    if not entries:
        if len(section) <= max_worklog_chars:
            return content
        return _join_sections(
            before,
            _clip(section, max_worklog_chars),
            after,
        )

    groups = query_term_groups(query)
    scored = [
        (_entry_score(entry, groups), index, entry)
        for index, entry in enumerate(entries)
    ]
    matches = [item for item in scored if item[0][0] > 0]
    if matches:
        matches.sort(key=lambda item: (-item[0][0], -item[0][1], item[1]))
        selected = matches[:max_worklog_entries]
    else:
        selected = scored[:max_worklog_entries]

    header = (
        "## Work log\n"
        f"_Work log projected: showing {min(len(selected), len(entries))} "
        f"of {len(entries)} entries within {max_worklog_chars} characters._"
    )
    budget = max(0, max_worklog_chars - len(header) - 2)
    chunks: list[str] = []
    for _, _, entry in selected:
        if budget <= 0:
            break
        clipped = _clip(entry, budget)
        chunks.append(clipped)
        budget -= len(clipped) + 2
    worklog = header + ("\n\n" + "\n\n".join(chunks) if chunks else "")
    return _join_sections(before, worklog, after)


def project_context_records(
    records: list[dict[str, Any]],
    query: str,
) -> list[dict[str, Any]]:
    projected: list[dict[str, Any]] = []
    for record in records:
        if not isinstance(record, dict):
            continue
        copied = dict(record)
        content = copied.get("content")
        if isinstance(content, str):
            copied["content"] = project_record_content(content, query)
        projected.append(copied)
    return projected
