from __future__ import annotations

from pathlib import Path

from server.db import Database
from server.indexer import Indexer
from server.query_expansion import plural_variants
from server.retrieval import Retriever, tokenize

from .helpers import write_record


def test_tokenize_expands_indonesian_terms() -> None:
    tokens = tokenize("standar keputusan teknis")
    assert "standar" in tokens
    assert "standard" in tokens
    assert "keputusan" in tokens
    assert "decision" in tokens
    assert "technical" in tokens


def test_indonesian_query_retrieves_english_record(tmp_path: Path) -> None:
    vault = tmp_path / "vault"
    db = Database(tmp_path / "pir.sqlite3")
    db.initialize()
    write_record(
        vault / "10-Intellectual-Standards" / "decision.md",
        "standard-decision-quality",
        title="Decision Quality",
        domain="10-Intellectual-Standards",
        record_type="standard",
        body="# Decision Quality\n\nA good technical decision compares options and trade-offs.",
    )
    Indexer(vault, db).rebuild()

    hits = Retriever(db).search("standar keputusan teknis", limit=3)

    assert hits
    assert hits[0].id == "standard-decision-quality"


def test_plural_variant_is_added_for_regular_nouns() -> None:
    assert plural_variants("decisions") == ["decisions", "decision"]


def test_tokenize_drops_stopwords() -> None:
    tokens = tokenize("How does Ahmad prefer to make decisions?")

    assert "ahmad" in tokens
    assert "decision" in tokens
    assert "does" not in tokens
    assert "make" not in tokens


def test_plural_variants_protect_non_plural_s_endings() -> None:
    protected = ("analysis", "status", "access", "does", "series", "policies", "progres")

    for word in protected:
        variants = plural_variants(word)
        assert variants == [word]

    all_tokens = tokenize("analysis status access does series")
    assert "analysi" not in all_tokens
    assert "statu" not in all_tokens
    assert "acces" not in all_tokens
    assert "doe" not in all_tokens
    assert "sery" not in all_tokens
    assert "progres" in tokenize("progres")
    assert "progre" not in tokenize("progres")


def test_plural_query_retrieves_singular_decision_record(tmp_path: Path) -> None:
    vault = tmp_path / "vault"
    db = Database(tmp_path / "pir.sqlite3")
    db.initialize()
    write_record(
        vault / "01-Cognition" / "decision.md",
        "cognition-decision-and-learning-style",
        title="Decision and Learning Style",
        domain="01-Cognition",
        record_type="profile",
        tags=["cognition", "decision-making", "learning"],
        body=(
            "# Decision and Learning Style\n\n"
            "Ahmad prefers deep analysis before making a decision."
        ),
    )
    distractors = [
        ("06-Feedback", "feedback-initial", "Initial Feedback"),
        ("05-Preferences", "preferences-work", "Work Preferences"),
        ("10-Intellectual-Standards", "standard-decision-quality", "Decision Quality"),
        ("02-Communication", "communication-preferences", "Communication Preferences"),
        ("09-Dashboards", "dashboard-overview", "Personal Overview"),
    ]
    for domain, record_id, title in distractors:
        write_record(
            vault / domain / f"{record_id}.md",
            record_id,
            title=title,
            domain=domain,
            tags=["feedback", "preferences"],
            body=(
                "# Note\n\n"
                "Ahmad prefers to make decisions with clear preferences and feedback."
            ),
        )
    Indexer(vault, db).rebuild()

    hits = Retriever(db).search(
        "How does Ahmad prefer to make decisions?",
        limit=5,
        fallback=False,
    )

    assert "cognition-decision-and-learning-style" in [hit.id for hit in hits]
