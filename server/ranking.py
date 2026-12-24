"""Domain hints and token normalisation for deterministic relevance scoring."""

from __future__ import annotations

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
