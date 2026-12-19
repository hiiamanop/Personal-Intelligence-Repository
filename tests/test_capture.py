from __future__ import annotations

import os
import stat
import time
from datetime import date, timedelta
from pathlib import Path

import pytest

from server.capture import (
    CaptureError,
    capture_inbox,
    capture_note,
    capture_status,
    refresh_inbox_dashboard,
)
from server.db import Database
from server.indexer import Indexer
from server.retrieval import Retriever

from .helpers import write_record


def make_store(tmp_path: Path) -> tuple[Database, Indexer, Path]:
    vault = tmp_path / "vault"
    (vault / "Inbox").mkdir(parents=True)
    db = Database(tmp_path / "pir.sqlite3")
    db.initialize()
    return db, Indexer(vault, db), vault


def test_capture_plain_note(tmp_path: Path) -> None:
    db, indexer, vault = make_store(tmp_path)
    source = vault / "Inbox" / "quick.md"
    source.write_text("# Quick Note\n\nBody text.\n", encoding="utf-8")

    result = capture_note(vault, db, indexer, "Inbox/quick.md")

    assert result.status == "captured"
    assert result.record_id.startswith("knowledge-quick-note")
    assert result.path.startswith("03-Knowledge/")
    assert not source.exists()
    destination = vault / result.path
    assert destination.exists()
    text = destination.read_text(encoding="utf-8")
    assert "# Quick Note\n\nBody text." in text
    assert "domain: 03-Knowledge" in text
    assert "confidence: unverified" in text
    assert "verification: pending" in text
    assert "obsidian:Inbox/quick.md" in text

    record = Retriever(db).get_record(result.record_id)
    assert record is not None
    assert record.title == "Quick Note"


def test_capture_preserves_existing_frontmatter_and_body(tmp_path: Path) -> None:
    db, indexer, vault = make_store(tmp_path)
    source = vault / "Inbox" / "preference.md"
    source.write_text(
        "\n".join(
            [
                "---",
                "title: Existing Preference",
                "domain: 05-Preferences",
                "record_type: preference",
                "tags: [existing]",
                "aliases: [pref]",
                "sources: [conversation:2026-12-08]",
                "---",
                "",
                "# Existing Preference",
                "",
                "Keep the body intact.",
            ]
        ),
        encoding="utf-8",
    )

    result = capture_note(vault, db, indexer, source)
    destination = vault / result.path
    text = destination.read_text(encoding="utf-8")

    assert result.domain == "05-Preferences"
    assert result.record_type == "preference"
    assert "domain: 05-Preferences" in text
    assert "aliases:" in text
    assert "pref" in text
    assert "conversation:2026-12-08" in text
    assert "obsidian:Inbox/preference.md" in text
    assert "existing" in text
    assert "Keep the body intact." in text


def test_capture_honors_overrides(tmp_path: Path) -> None:
    db, indexer, vault = make_store(tmp_path)
    source = vault / "Inbox" / "note.md"
    source.write_text("# Original\n\nBody.\n", encoding="utf-8")

    result = capture_note(
        vault,
        db,
        indexer,
        "note.md",
        domain="06-Feedback",
        record_type="feedback",
        title="Custom Title",
        record_id="feedback-custom-title",
        tags=["captured"],
    )

    assert result.record_id == "feedback-custom-title"
    assert result.path == "06-Feedback/feedback-custom-title.md"
    assert result.domain == "06-Feedback"
    assert result.record_type == "feedback"
    assert result.title == "Custom Title"
    text = (vault / result.path).read_text(encoding="utf-8")
    assert "captured" in text


def test_capture_dry_run_changes_nothing(tmp_path: Path) -> None:
    db, indexer, vault = make_store(tmp_path)
    source = vault / "Inbox" / "dry.md"
    source.write_text("# Dry Run\n\nBody.\n", encoding="utf-8")
    before = db.record_count()

    result = capture_note(vault, db, indexer, "dry.md", dry_run=True)

    assert result.status == "dry-run"
    assert source.exists()
    assert not (vault / result.path).exists()
    assert db.record_count() == before


def test_capture_rejects_paths_outside_inbox(tmp_path: Path) -> None:
    db, indexer, vault = make_store(tmp_path)
    outside = vault / "03-Knowledge" / "outside.md"
    outside.parent.mkdir(parents=True)
    outside.write_text("# Outside\n\nBody.\n", encoding="utf-8")

    with pytest.raises(CaptureError):
        capture_note(vault, db, indexer, outside)

    with db.connect() as connection:
        event = connection.execute(
            "SELECT event_type, details FROM audit_log WHERE event_type = 'capture_path_rejected' ORDER BY id DESC LIMIT 1"
        ).fetchone()
    assert event is not None
    assert "outside.md" in event["details"]


def test_inbox_symlink_escape_is_skipped_and_audited(tmp_path: Path) -> None:
    db, indexer, vault = make_store(tmp_path)
    outside = tmp_path / "outside-secret.md"
    outside.write_text(
        "# Extremely Secret Outside Title\n\nDo not expose outside vault.\n",
        encoding="utf-8",
    )
    link = vault / "Inbox" / "escape.md"
    link.symlink_to(outside)

    status = capture_status(vault, db, indexer, refresh=True, force=True)

    assert status["inbox_count"] == 0
    dashboard = vault / "09-Dashboards" / "inbox.md"
    if dashboard.exists():
        text = dashboard.read_text(encoding="utf-8")
        assert "Extremely Secret Outside Title" not in text
        assert "Do not expose outside vault." not in text

    with pytest.raises(CaptureError):
        capture_note(vault, db, indexer, "escape.md")

    with db.connect() as connection:
        rows = connection.execute(
            "SELECT details FROM audit_log WHERE event_type = 'capture_path_rejected'"
        ).fetchall()
    assert len(rows) == 1
    assert "escape.md" in rows[0]["details"]
    assert "Do not expose outside vault." not in rows[0]["details"]


def test_capture_restricted_note(tmp_path: Path) -> None:
    db, indexer, vault = make_store(tmp_path)
    source = vault / "Inbox" / "secret.md"
    source.write_text("# Secret\n\nPrivate detail.\n", encoding="utf-8")

    result = capture_note(
        vault,
        db,
        indexer,
        "secret.md",
        domain="07-Memory",
        record_type="memory",
        sensitivity="restricted",
    )

    destination = vault / result.path
    assert destination.exists()
    assert destination.parent == vault / "07-Memory" / "restricted"
    assert stat.S_IMODE(destination.stat().st_mode) & 0o077 == 0
    assert stat.S_IMODE(destination.parent.stat().st_mode) & 0o077 == 0


def test_capture_all_reports_partial_failure(tmp_path: Path) -> None:
    db, indexer, vault = make_store(tmp_path)
    write_record(
        vault / "03-Knowledge" / "existing.md",
        "knowledge-existing",
        title="Existing",
        domain="03-Knowledge",
        record_type="knowledge",
        body="# Existing\n\nAlready here.",
    )
    indexer.index_path(vault / "03-Knowledge" / "existing.md")

    (vault / "Inbox" / "one.md").write_text("# One\n\nBody one.\n", encoding="utf-8")
    (vault / "Inbox" / "two.md").write_text("# Two\n\nBody two.\n", encoding="utf-8")
    (vault / "Inbox" / "bad.md").write_text(
        "---\nid: knowledge-existing\ntitle: Bad\n---\n\n# Bad\n\nDuplicate.\n",
        encoding="utf-8",
    )

    result = capture_inbox(vault, db, indexer)

    assert len(result.captured) == 2
    assert len(result.failed) == 1
    assert "already exists" in (result.failed[0].error or "")
    assert (vault / "Inbox" / "bad.md").exists()


def test_capture_all_skips_recent_notes(tmp_path: Path) -> None:
    db, indexer, vault = make_store(tmp_path)
    recent = vault / "Inbox" / "recent.md"
    old = vault / "Inbox" / "old.md"
    recent.write_text("# Recent\n\nStill editing.\n", encoding="utf-8")
    old.write_text("# Old\n\nReady.\n", encoding="utf-8")
    now = time.time()
    os.utime(recent, (now, now))
    os.utime(old, (now - 120, now - 120))

    result = capture_inbox(vault, db, indexer, min_age_seconds=60)

    assert len(result.captured) == 1
    assert result.captured[0].source == "Inbox/old.md"
    assert len(result.skipped) == 1
    assert result.skipped[0].source == "Inbox/recent.md"
    assert "modified less than 60 seconds" in (result.skipped[0].error or "")
    assert recent.exists()
    assert not old.exists()


def test_capture_all_skips_todays_daily_note(tmp_path: Path) -> None:
    db, indexer, vault = make_store(tmp_path)
    daily = vault / "Inbox" / "Daily"
    daily.mkdir(parents=True)
    today = daily / f"{date.today().isoformat()}.md"
    yesterday = daily / f"{(date.today() - timedelta(days=1)).isoformat()}.md"
    today.write_text("# Today\n\nStill writing.\n", encoding="utf-8")
    yesterday.write_text("# Yesterday\n\nDone.\n", encoding="utf-8")

    result = capture_inbox(vault, db, indexer)

    assert len(result.skipped) == 1
    assert result.skipped[0].source == f"Inbox/Daily/{date.today().isoformat()}.md"
    assert len(result.captured) == 1
    captured = result.captured[0]
    assert captured.domain == "07-Memory"
    assert captured.record_type == "memory"
    assert captured.path.startswith("07-Memory/memory-")
    assert today.exists()
    assert not yesterday.exists()


def test_capture_status_and_inbox_dashboard(tmp_path: Path) -> None:
    db, indexer, vault = make_store(tmp_path)
    (vault / "Inbox" / "waiting.md").write_text("# Waiting\n\nBody.\n", encoding="utf-8")
    bad = vault / "03-Knowledge" / "bad.md"
    bad.parent.mkdir(parents=True)
    bad.write_text("# Bad\n\nNo frontmatter.\n", encoding="utf-8")
    indexer.sync()

    status = capture_status(vault, db, indexer, refresh=True)
    assert status["inbox_count"] == 1
    assert status["inbox"][0]["path"] == "Inbox/waiting.md"
    assert any(item["path"] == "03-Knowledge/bad.md" for item in status["index_errors"])

    dashboard = vault / "09-Dashboards" / "inbox.md"
    assert dashboard.exists()
    text = dashboard.read_text(encoding="utf-8")
    assert "Inbox/waiting.md" in text
    assert "03-Knowledge/bad.md" in text

    assert refresh_inbox_dashboard(vault, db, indexer) is None


def test_indexer_stores_sync_errors(tmp_path: Path) -> None:
    db, indexer, vault = make_store(tmp_path)
    (vault / "03-Knowledge" / "bad.md").parent.mkdir(parents=True)
    (vault / "03-Knowledge" / "bad.md").write_text(
        "# Bad\n\nNo frontmatter.\n", encoding="utf-8"
    )

    stats = indexer.sync()

    assert stats.errors
    raw = db.get_meta("last_sync_errors")
    assert raw is not None
    assert "03-Knowledge/bad.md" in raw
    assert db.get_meta("last_sync_at") is not None
