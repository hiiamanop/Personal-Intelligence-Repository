"""Deterministic reranking for retrieval results."""

from __future__ import annotations

from .models import RetrievalHit
from .query_expansion import plural_variants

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
        "karier",
        "profile",
        "profil",
        "background",
        "latar belakang",
        "identitas",
        "principal engineer",
        "ai engineer",
        "github handle",
        "based",
        "goal",
        "tujuan",
        "location",
        "lokasi",
    ],
    "01-Cognition": [
        "decision",
        "keputusan",
        "memutuskan",
        "decide",
        "learn",
        "belajar",
        "pembelajaran",
        "learning",
        "think",
        "berpikir",
        "adhd",
        "focus",
        "fokus",
        "mvp",
        "progress",
        "progres",
        "kemajuan",
        "style",
        "gaya",
    ],
    "02-Communication": [
        "punctuation",
        "tanda baca",
        "writing",
        "tulisan",
        "menulis",
        "write",
        "tone",
        "language",
        "bahasa",
        "komunikasi",
        "comment",
        "komentar",
        "documentation",
        "dokumentasi",
        "format",
        "style",
        "gaya",
    ],
    "03-Knowledge": [
        "knowledge",
        "pengetahuan",
        "concept",
        "learned",
        "reference",
        "referensi",
    ],
    "04-Projects": [
        "pir",
        "project",
        "proyek",
        "architecture",
        "arsitektur",
        "service",
        "layanan",
        "phase",
        "fase",
        "lifespan",
        "launchagent",
        "mcp",
        "implementation",
        "implementasi",
    ],
    "05-Preferences": [
        "tool",
        "alat",
        "tools",
        "github",
        "google",
        "integration",
        "integrasi",
        "workflow",
        "preference",
        "preferensi",
        "prefer",
        "infrastructure",
        "infrastruktur",
        "dependency",
        "dependensi",
    ],
    "06-Feedback": [
        "feedback",
        "umpan balik",
        "correction",
        "koreksi",
        "dislike",
        "tidak suka",
        "annoying",
        "mengganggu",
        "open loop",
        "unfinished",
    ],
    "07-Memory": [
        "memory",
        "memori",
        "ingatan",
        "remember",
        "candidate",
        "kandidat",
        "proposal",
        "usulan",
    ],
    "08-Evidence": [
        "evidence",
        "bukti",
        "source",
        "sumber",
        "research",
        "riset",
        "citation",
        "kutipan",
        "github profile",
        "fastapi",
        "documentation",
        "dokumentasi",
    ],
    "09-Dashboards": [
        "dashboard",
        "dasbor",
        "overview",
        "ringkasan",
        "navigation",
        "navigasi",
    ],
    "10-Intellectual-Standards": [
        "standard",
        "standar",
        "integrity",
        "integritas",
        "engineering philosophy",
        "filosofi",
        "decision quality",
        "kualitas keputusan",
        "anti-pattern",
        "anti-pola",
        "prohibited",
        "root cause",
        "akar masalah",
        "quality",
        "kualitas",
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
            # The join above turns "Ahmad's" into "ahmads"; do not derive a false "ahmad".
            if "'" not in raw and "’" not in raw:
                words.update(plural_variants(word))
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
        domain_weight: float = 0.4,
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
