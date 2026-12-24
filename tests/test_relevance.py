from __future__ import annotations

from server.models import RetrievalHit
from server.query_expansion import plural_variants, query_term_groups
from server.relevance import analyze_hit, is_relevant, rank_hits


def make_hit(
    record_id: str,
    title: str,
    domain: str,
    record_type: str,
    content: str,
    *,
    tags: list[str] | None = None,
    score: float = -1.0,
) -> RetrievalHit:
    return RetrievalHit(
        id=record_id,
        title=title,
        domain=domain,
        record_type=record_type,
        confidence="confirmed",
        sensitivity="private",
        verification="verified-by-owner",
        tags=tags or [],
        path=f"{domain}/{record_id}.md",
        content=content,
        score=score,
    )


def test_query_term_groups_filter_stopwords_and_expand_phrases() -> None:
    groups = query_term_groups("kamu inget nggak aku suka tanda baca apa di tulisan?")
    variants = [set(group) for group in groups]

    assert len(groups) == 3
    assert any("punctuation" in group for group in variants)
    assert any("prefer" in group for group in variants)
    assert any("writing" in group for group in variants)
    assert all(
        not group & {"kamu", "inget", "nggak", "aku", "apa", "di"}
        for group in variants
    )


def test_plural_variants_produce_both_directions() -> None:
    assert plural_variants("decision") == ["decision", "decisions"]
    assert plural_variants("decisions") == ["decisions", "decision"]
    assert plural_variants("memory") == ["memory", "memories"]


def test_analyze_hit_selects_matching_heading_for_snippet() -> None:
    groups = query_term_groups("tanda baca di tulisan")
    hit = make_hit(
        "communication-preferences",
        "Communication Preferences",
        "02-Communication",
        "preference",
        (
            "# Communication Preferences\n\n"
            "## Language\n\nUse plain sentences.\n\n"
            "## Punctuation\n\nAvoid colons and semicolons in explanations.\n"
        ),
        tags=["communication", "writing"],
    )
    frequencies = {group: 1 for group in groups}

    profile = analyze_hit(
        "tanda baca di tulisan",
        groups,
        hit,
        frequencies,
        10,
    )

    assert profile.snippet.startswith("Punctuation:")
    assert "Avoid colons" in profile.snippet


def test_rank_hits_drops_record_matching_only_one_query_term() -> None:
    query = "preferensi tooling"
    groups = query_term_groups(query)
    relevant = make_hit(
        "preferences-work-and-tooling",
        "Work and Tooling Preferences",
        "05-Preferences",
        "preference",
        "## Tools\n\nAhmad uses local tools for engineering.",
        tags=["preferences", "tooling"],
        score=-5.0,
    )
    noise = make_hit(
        "project-noise",
        "Unrelated Project",
        "04-Projects",
        "project",
        "The work log mentions tooling once among many unrelated status notes.",
        score=-4.0,
    )
    frequencies = {groups[0]: 5, groups[1]: 2}

    ranked = rank_hits(query, groups, [noise, relevant], frequencies, 37, 5)

    assert [hit.id for hit in ranked] == ["preferences-work-and-tooling"]
    assert ranked[0].snippet


def test_canonical_body_match_passes_for_non_project_records_only() -> None:
    query = "adhd fokus"
    groups = query_term_groups(query)
    frequencies = {group: 1 for group in groups}
    text = "He has ADHD. Focus and completion matter more than open loops."
    profile = make_hit(
        "identity-ahmad-core",
        "Ahmad Core Profile",
        "00-Identity",
        "profile",
        text,
    )
    project = make_hit(
        "project-noise",
        "Unrelated Project",
        "04-Projects",
        "project",
        text,
    )

    canonical_profile = analyze_hit(query, groups, profile, frequencies, 37)
    project_profile = analyze_hit(query, groups, project, frequencies, 37)

    assert is_relevant(canonical_profile, profile) is True
    assert is_relevant(project_profile, project) is False


def test_strict_gate_rejects_single_term_canonical_body_match() -> None:
    groups = query_term_groups("typescript")
    frequencies = {groups[0]: 4}
    hit = make_hit(
        "dashboard-project-register",
        "Project Register",
        "09-Dashboards",
        "dashboard",
        "The service is written in TypeScript.",
    )
    profile = analyze_hit("typescript", groups, hit, frequencies, 37)

    assert is_relevant(profile, hit) is True
    assert is_relevant(profile, hit, strict=True) is False
