"""Deterministic reranking for retrieval results."""

from __future__ import annotations

from .models import RetrievalHit

STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "for",
    "from",
    "in",
    "is",
    "it",
    "its",
    "of",
    "on",
    "or",
    "that",
    "the",
    "this",
    "to",
    "was",
    "were",
    "what",
    "when",
    "where",
    "who",
    "why",
    "how",
    "with",
}

DOMAIN_HINTS = {
    "00-Identity": [
        "career",
        "profile",
        "background",
        "principal engineer",
        "ai engineer",
        "github handle",
        "based",
        "goal",
        "location",
    ],
    "01-Cognition": [
        "decision",
        "decide",
        "learn",
        "learning",
        "think",
        "adhd",
        "focus",
        "mvp",
        "progress",
        "style",
    ],
    "02-Communication": [
        "punctuation",
        "writing",
        "write",
        "tone",
        "language",
        "comment",
        "documentation",
        "format",
        "style",
    ],
    "03-Knowledge": [
        "knowledge",
        "concept",
        "learned",
        "reference",
    ],
    "04-Projects": [
        "pir",
        "project",
        "architecture",
        "service",
        "phase",
        "lifespan",
        "launchagent",
        "mcp",
        "implementation",
    ],
    "05-Preferences": [
        "tool",
        "tools",
        "github",
        "google",
        "integration",
        "workflow",
        "preference",
        "prefer",
        "infrastructure",
        "dependency",
    ],
    "06-Feedback": [
        "feedback",
        "correction",
        "dislike",
        "annoying",
        "open loop",
        "unfinished",
    ],
    "07-Memory": [
        "memory",
        "remember",
        "candidate",
        "proposal",
    ],
    "08-Evidence": [
        "evidence",
        "source",
        "research",
        "citation",
        "github profile",
        "fastapi",
        "documentation",
    ],
    "09-Dashboards": [
        "dashboard",
        "overview",
        "navigation",
    ],
    "10-Intellectual-Standards": [
        "standard",
        "integrity",
        "engineering philosophy",
        "decision quality",
        "anti-pattern",
        "prohibited",
        "root cause",
        "quality",
    ],
}

CONFIDENCE_WEIGHT = {
    "confirmed": 1.0,
    "observed": 0.7,
    "hypothesis": 0.3,
    "unverified": 0.1,
}


def tokens(text: str) -> set[str]:
    lowered = text.lower()
    words = set()
    for raw in lowered.replace("/", " ").replace("-", " ").split():
        word = "".join(char for char in raw if char.isalnum() or char == "_")
        if word and word not in STOPWORDS:
            words.add(word)
    return words


def infer_domains(query: str) -> set[str]:
    lowered = query.lower()
    query_tokens = tokens(query)
    domains: set[str] = set()
    for domain, hints in DOMAIN_HINTS.items():
        for hint in hints:
            if " " in hint:
                if hint in lowered:
                    domains.add(domain)
                    break
            elif hint in query_tokens:
                domains.add(domain)
                break
    return domains


class Reranker:
    def __init__(
        self,
        title_weight: float = 1.5,
        tag_weight: float = 0.8,
        domain_weight: float = 1.2,
        confidence_weight: float = 0.3,
        preserve_top: bool = True,
    ) -> None:
        self.title_weight = title_weight
        self.tag_weight = tag_weight
        self.domain_weight = domain_weight
        self.confidence_weight = confidence_weight
        self.preserve_top = preserve_top

    def rerank(self, query: str, hits: list[RetrievalHit]) -> list[RetrievalHit]:
        if not hits:
            return hits
        if self.preserve_top and len(hits) > 1:
            return [hits[0], *self._score(query, hits[1:])]
        return self._score(query, hits)

    def _score(self, query: str, hits: list[RetrievalHit]) -> list[RetrievalHit]:
        query_tokens = tokens(query)
        domains = infer_domains(query)
        if not query_tokens and not domains:
            return hits

        scored: list[tuple[float, RetrievalHit]] = []
        for hit in hits:
            base = -hit.score if hit.score is not None and hit.score < 0 else 0.0
            base_norm = base / (1.0 + base)
            title_overlap = self._overlap(query_tokens, tokens(hit.title))
            tag_overlap = self._overlap(query_tokens, set(hit.tags))
            domain_match = 1.0 if hit.domain in domains else 0.0
            confidence = CONFIDENCE_WEIGHT.get(hit.confidence, 0.0)
            score = (
                base_norm
                + self.title_weight * title_overlap
                + self.tag_weight * tag_overlap
                + self.domain_weight * domain_match
                + self.confidence_weight * confidence
            )
            scored.append((score, hit))

        scored.sort(key=lambda item: item[0], reverse=True)
        return [hit for _, hit in scored]

    @staticmethod
    def _overlap(query: set[str], candidate: set[str]) -> float:
        if not query or not candidate:
            return 0.0
        return len(query & candidate) / len(query)
