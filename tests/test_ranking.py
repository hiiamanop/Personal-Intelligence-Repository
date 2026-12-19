from __future__ import annotations

from server.models import RetrievalHit
from server.ranking import Reranker, infer_domains, tokens


def hit(
    record_id: str,
    title: str,
    domain: str,
    score: float,
    tags: list[str] | None = None,
) -> RetrievalHit:
    return RetrievalHit(
        id=record_id,
        title=title,
        domain=domain,
        record_type="knowledge",
        confidence="confirmed",
        sensitivity="private",
        verification="verified-by-owner",
        tags=tags or [],
        path=f"{domain}/{record_id}.md",
        content="Example content.",
        score=score,
    )


def test_infer_domains() -> None:
    assert "00-Identity" in infer_domains("What is Ahmad's career goal?")
    assert "01-Cognition" in infer_domains("How does ADHD affect focus?")
    assert "02-Communication" in infer_domains("What punctuation should be avoided?")
    assert "10-Intellectual-Standards" in infer_domains("root cause engineering philosophy")


def test_reranker_prefers_domain_and_title_match() -> None:
    unrelated = hit("unrelated", "Unrelated Note", "03-Knowledge", -5.0)
    relevant = hit("relevant", "Ahmad Career Profile", "00-Identity", -1.0)

    ranked = Reranker(preserve_top=False).rerank("career goal", [unrelated, relevant])

    assert [item.id for item in ranked] == ["relevant", "unrelated"]


def test_reranker_tokens_include_singular_plural_variant() -> None:
    query_tokens = tokens("How does Ahmad prefer to make decisions?")

    assert "decisions" in query_tokens
    assert "decision" in query_tokens


def test_infer_domains_uses_singular_plural_variant() -> None:
    domains = infer_domains("How does Ahmad prefer to make decisions?")

    assert "01-Cognition" in domains


def test_reranker_does_not_strip_possessive_s() -> None:
    query_tokens = tokens("What is Ahmad's communication language preference?")

    assert "ahmad" not in query_tokens


def test_default_domain_weight_keeps_small_evidence_dashboard_above_unrelated_project() -> None:
    query = "What evidence do we have about FastAPI lifespan events?"
    evidence = hit(
        "evidence-fastapi-lifespan-events-4ffd9c",
        "FastAPI Lifespan Events",
        "08-Evidence",
        -11.5864,
        tags=["evidence", "fastapi", "lifespan"],
    )
    dashboard = hit(
        "dashboard-research-log",
        "Research Log",
        "09-Dashboards",
        -9.5583,
        tags=["dashboard", "evidence", "research"],
    )
    project = hit(
        "project-ai-engineering-journey",
        "AI Engineering Journey",
        "04-Projects",
        0.0,
        tags=["project"],
    )

    ranked = Reranker().rerank(query, [evidence, project, dashboard])
    ids = [item.id for item in ranked]

    assert ids.index("dashboard-research-log") < ids.index("project-ai-engineering-journey")
