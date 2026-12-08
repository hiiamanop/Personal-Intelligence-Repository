from __future__ import annotations

from server.models import RetrievalHit
from server.ranking import Reranker, infer_domains


def hit(record_id: str, title: str, domain: str, score: float) -> RetrievalHit:
    return RetrievalHit(
        id=record_id,
        title=title,
        domain=domain,
        record_type="knowledge",
        confidence="confirmed",
        sensitivity="private",
        verification="verified-by-owner",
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
