"""Deterministic relevance scoring, gating, and passage snippets."""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

from .context_projection import content_without_worklog, has_history_intent
from .models import RetrievalHit
from .query_expansion import raw_tokens
from .ranking import CONFIDENCE_WEIGHT, infer_domains

# FTS5 column order is record_id, title, body, tags.
TITLE_BM25_WEIGHT = 6.0
BODY_BM25_WEIGHT = 1.0
TAGS_BM25_WEIGHT = 3.0

TITLE_IDF_WEIGHT = 3.0
HEADING_IDF_WEIGHT = 0.3
PASSAGE_IDF_WEIGHT = 0.3
BM25_SCORE_WEIGHT = 1.0
DOMAIN_SCORE_WEIGHT = 2.0
CONFIDENCE_SCORE_WEIGHT = 0.2

MIN_SCORE_RATIO = 0.8
SNIPPET_LIMIT = 700
WORKLOG_SCORE_WEIGHT = 1.0 / 3.0


@dataclass(frozen=True)
class Passage:
    heading: str
    text: str


@dataclass(frozen=True)
class HitProfile:
    total_terms: int
    resolved_terms: int
    matched_terms: int
    title_terms: int
    heading_terms: int
    passage_terms: int
    matched_idf: float
    title_idf: float
    heading_idf: float
    passage_idf: float
    domain_matched: bool
    score: float
    snippet: str


def split_passages(body: str) -> list[Passage]:
    passages: list[Passage] = []
    buffer: list[str] = []
    heading = ""

    def flush() -> None:
        if not buffer:
            return
        text = " ".join(buffer).strip()
        if text:
            passages.append(Passage(heading=heading, text=text))
        buffer.clear()

    for raw in body.splitlines():
        line = raw.strip()
        if line.startswith("#"):
            flush()
            heading = line.lstrip("#").strip()
        elif not line:
            flush()
        else:
            buffer.append(line)
    flush()
    if not passages:
        passages.append(Passage(heading="", text=body))
    return passages


def _token_set(text: str) -> set[str]:
    return set(raw_tokens(text))


def _compact(text: str) -> str:
    return " ".join(text.split())


def build_snippet(
    heading: str,
    text: str,
    variants: set[str],
    limit: int = SNIPPET_LIMIT,
) -> str:
    combined = _compact(f"{heading}: {text}" if heading else text)
    if len(combined) <= limit:
        return combined
    lowered = combined.lower()
    positions = [
        lowered.find(variant)
        for variant in variants
        if len(variant) >= 2 and lowered.find(variant) >= 0
    ]
    position = min(positions) if positions else 0
    start = max(0, position - 160)
    if start > 0:
        space = combined.find(" ", start)
        if space >= 0:
            start = space + 1
    end = min(len(combined), start + limit)
    snippet = combined[start:end].strip()
    if start > 0:
        snippet = f"...{snippet}"
    if end < len(combined):
        snippet = f"{snippet}..."
    return snippet[:limit]


def analyze_hit(
    query: str,
    groups: list[tuple[str, ...]],
    hit: RetrievalHit,
    document_frequencies: dict[tuple[str, ...], int],
    record_count: int,
    domains: set[str] | None = None,
    *,
    body: str | None = None,
) -> HitProfile:
    if domains is None:
        domains = infer_domains(query)

    text = hit.content if body is None else body
    if not groups:
        return HitProfile(
            total_terms=0,
            resolved_terms=0,
            matched_terms=0,
            title_terms=0,
            heading_terms=0,
            passage_terms=0,
            matched_idf=0.0,
            title_idf=0.0,
            heading_idf=0.0,
            passage_idf=0.0,
            domain_matched=False,
            score=0.0,
            snippet=build_snippet("", text, set()),
        )

    idfs = {
        group: math.log((record_count + 1) / (document_frequencies.get(group, 0) + 1))
        for group in groups
    }
    group_variants = {group: set(group) for group in groups}
    title_tokens = _token_set(hit.title)
    tag_tokens = _token_set(" ".join(hit.tags))
    passages = split_passages(text)
    passage_data: list[tuple[Passage, set[str], set[str]]] = []
    for passage in passages:
        heading_tokens = _token_set(passage.heading) if passage.heading else set()
        passage_tokens = heading_tokens | _token_set(passage.text)
        passage_data.append((passage, heading_tokens, passage_tokens))

    matched: list[tuple[str, ...]] = []
    title_matches: list[tuple[str, ...]] = []
    heading_matches: list[tuple[str, ...]] = []
    for group in groups:
        variants = group_variants[group]
        in_title = bool(title_tokens & variants)
        in_tags = bool(tag_tokens & variants)
        found = in_title or in_tags
        heading_match = False
        for _, heading_tokens, passage_tokens in passage_data:
            if heading_tokens & variants:
                heading_match = True
            if passage_tokens & variants:
                found = True
        if found:
            matched.append(group)
        if in_title or in_tags:
            title_matches.append(group)
        if heading_match:
            heading_matches.append(group)

    best_key: tuple[float, int] | None = None
    best_passage: Passage | None = None
    best_matches: list[tuple[str, ...]] = []
    for passage, heading_tokens, passage_tokens in passage_data:
        present = [
            group for group in groups if passage_tokens & group_variants[group]
        ]
        heading_present = [
            group for group in groups if heading_tokens & group_variants[group]
        ]
        key = (
            sum(idfs[group] for group in present)
            + sum(idfs[group] for group in heading_present),
            len(present),
        )
        if best_key is None or key > best_key:
            best_key = key
            best_passage = passage
            best_matches = present

    snippet_source = best_passage or (passages[0] if passages else Passage("", ""))
    variants = {variant for group in groups for variant in group}
    snippet = build_snippet(
        snippet_source.heading,
        snippet_source.text,
        variants,
    )

    base = -hit.score if hit.score is not None and hit.score < 0 else 0.0
    bm25_norm = base / (1.0 + base) if base else 0.0
    domain_matched = hit.domain in domains
    confidence = CONFIDENCE_WEIGHT.get(hit.confidence, 0.0)

    matched_idf = sum(idfs[group] for group in matched)
    title_idf = sum(idfs[group] for group in title_matches)
    heading_idf = sum(idfs[group] for group in heading_matches)
    passage_idf = sum(idfs[group] for group in best_matches)

    score = (
        matched_idf
        + TITLE_IDF_WEIGHT * title_idf
        + HEADING_IDF_WEIGHT * heading_idf
        + PASSAGE_IDF_WEIGHT * passage_idf
        + BM25_SCORE_WEIGHT * bm25_norm
        + (DOMAIN_SCORE_WEIGHT if domain_matched else 0.0)
        + CONFIDENCE_SCORE_WEIGHT * confidence
    )
    resolved_terms = sum(
        1 for group in groups if document_frequencies.get(group, 0) > 0
    )
    return HitProfile(
        total_terms=len(groups),
        resolved_terms=resolved_terms,
        matched_terms=len(matched),
        title_terms=len(title_matches),
        heading_terms=len(heading_matches),
        passage_terms=len(best_matches),
        matched_idf=matched_idf,
        title_idf=title_idf,
        heading_idf=heading_idf,
        passage_idf=passage_idf,
        domain_matched=domain_matched,
        score=score,
        snippet=snippet,
    )


def is_relevant(profile: HitProfile, hit: RetrievalHit, strict: bool = False) -> bool:
    required = 1 if profile.resolved_terms <= 1 else 2
    if profile.matched_terms < required:
        return False
    if profile.title_terms >= 1 or profile.domain_matched:
        return True
    if hit.record_type == "project":
        return False
    if strict and profile.resolved_terms < 2:
        return False
    return profile.matched_terms == profile.resolved_terms


def rank_hits(
    query: str,
    groups: list[tuple[str, ...]],
    hits: list[RetrievalHit],
    document_frequencies: dict[tuple[str, ...], int],
    record_count: int,
    limit: int,
    strict: bool = False,
) -> list[RetrievalHit]:
    domains = infer_domains(query)
    scored: list[tuple[float, str, RetrievalHit]] = []
    for hit in hits:
        durable_content = (
            None if has_history_intent(query) else content_without_worklog(hit.content)
        )
        if durable_content is None:
            profile = analyze_hit(
                query,
                groups,
                hit,
                document_frequencies,
                record_count,
                domains,
            )
        else:
            full_profile = analyze_hit(
                query,
                groups,
                hit,
                document_frequencies,
                record_count,
                domains,
            )
            durable_profile = analyze_hit(
                query,
                groups,
                hit,
                document_frequencies,
                record_count,
                domains,
                body=durable_content,
            )
            # Work log text is append-only history. It keeps a discounted signal
            # unless the query asks for history, so long logs cannot outrank
            # durable record content.
            profile = replace(
                durable_profile,
                score=durable_profile.score
                + WORKLOG_SCORE_WEIGHT
                * max(0.0, full_profile.score - durable_profile.score),
            )
        if not is_relevant(profile, hit, strict=strict):
            continue
        hit.snippet = profile.snippet
        scored.append((profile.score, hit.id, hit))
    if not scored:
        return []
    scored.sort(key=lambda item: (-item[0], item[1]))
    top_score = scored[0][0]
    if top_score > 0:
        cutoff = top_score * MIN_SCORE_RATIO
        scored = [item for item in scored if item[0] >= cutoff]
    return [item[2] for item in scored[:limit]]
