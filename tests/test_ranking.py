from __future__ import annotations

from server.ranking import infer_domains, tokens


def test_infer_domains() -> None:
    assert "00-Identity" in infer_domains("What is Ahmad's career goal?")
    assert "01-Cognition" in infer_domains("How does ADHD affect focus?")
    assert "02-Communication" in infer_domains("What punctuation should be avoided?")
    assert "10-Intellectual-Standards" in infer_domains("root cause engineering philosophy")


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
