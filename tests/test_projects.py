from __future__ import annotations

from pathlib import Path

import pytest

from server.db import Database
from server.indexer import Indexer
from server.projects import (
    ProjectError,
    append_work_log,
    audit_projects,
    create_project,
    list_projects,
    project_summaries,
)
from server.retrieval import Retriever
from .helpers import write_record


def make_project_store(tmp_path: Path) -> tuple[Database, Indexer, Path]:
    vault = tmp_path / "vault"
    db = Database(tmp_path / "pir.sqlite3")
    db.initialize()
    return db, Indexer(vault, db), vault


def test_create_project_flat(tmp_path: Path) -> None:
    db, indexer, vault = make_project_store(tmp_path)

    result = create_project(
        vault,
        db,
        indexer,
        name="Kawal",
        description="Trust-aware report orchestration.",
    )

    assert result.record_id == "project-kawal"
    assert result.path == "04-Projects/project-kawal.md"
    assert result.subfolder is False
    assert (vault / result.path).exists()
    assert db.record_count() == 2
    assert (vault / "09-Dashboards" / "project-register.md").exists()

    record = Retriever(db).get_record("project-kawal")
    assert record is not None
    assert record.title == "Kawal"
    assert record.domain == "04-Projects"

    with db.connect() as connection:
        audit = connection.execute(
            "SELECT COUNT(*) AS count FROM audit_log WHERE event_type = 'project_created'"
        ).fetchone()["count"]
    assert audit == 1


def test_create_project_in_subfolder(tmp_path: Path) -> None:
    db, indexer, vault = make_project_store(tmp_path)

    result = create_project(
        vault,
        db,
        indexer,
        name="Kawal",
        description="Trust-aware report orchestration.",
        subfolder=True,
    )

    assert result.record_id == "project-kawal"
    assert result.path == "04-Projects/kawal/project.md"
    assert result.subfolder is True
    assert (vault / result.path).exists()
    assert Retriever(db).get_record("project-kawal") is not None


def test_duplicate_project_is_rejected(tmp_path: Path) -> None:
    db, indexer, vault = make_project_store(tmp_path)
    create_project(vault, db, indexer, name="Kawal")

    with pytest.raises(ProjectError):
        create_project(vault, db, indexer, name="Kawal")


def test_project_audit_and_fix(tmp_path: Path) -> None:
    db, indexer, vault = make_project_store(tmp_path)
    root = tmp_path / "repos"
    alpha = root / "alpha"
    beta = root / "beta"
    (alpha / ".git").mkdir(parents=True)
    (beta / ".git").mkdir(parents=True)

    create_project(
        vault,
        db,
        indexer,
        name="Alpha",
        repo=str(alpha),
        subfolder=True,
    )

    audit = audit_projects(vault, db, indexer, root)
    assert len(audit.repositories) == 2
    assert audit.recorded == [str(alpha.resolve())]
    assert audit.missing == [str(beta.resolve())]

    fixed = audit_projects(vault, db, indexer, root, fix=True, subfolder=True)
    assert "project-beta" in fixed.created
    assert (vault / "04-Projects" / "beta" / "project.md").exists()
    assert len(list_projects(db)) == 2

    final = audit_projects(vault, db, indexer, root)
    assert final.missing == []


def test_append_work_log_updates_record_and_dashboard(tmp_path: Path) -> None:
    db, indexer, vault = make_project_store(tmp_path)
    create_project(vault, db, indexer, name="Kawal", subfolder=True)

    result = append_work_log(
        vault,
        db,
        indexer,
        project="kawal",
        title="Work log flow",
        goal="Record what happened during the session.",
        actions=["Added the work log service.", "Wired the CLI and MCP tool."],
        decisions=["Keep the log inside the project record."],
        evidence=["The test suite passes."],
        next_step="Use the log at the end of every session.",
        status="Active. The work log is wired.",
    )

    assert result.record_id == "project-kawal"
    assert result.version == 2
    record = Retriever(db).get_record("project-kawal")
    assert record is not None
    assert "## Work log" in record.content
    assert "Work log flow" in record.content
    assert "Active. The work log is wired." in record.content

    dashboard = (vault / "09-Dashboards" / "project-register.md").read_text(
        encoding="utf-8"
    )
    assert "[[04-Projects/kawal/project\\|Kawal]]" in dashboard
    assert "Active. The work log is wired." in dashboard

    with db.connect() as connection:
        count = connection.execute(
            "SELECT COUNT(*) AS count FROM audit_log WHERE event_type = 'worklog_appended'"
        ).fetchone()["count"]
    assert count == 1


def test_append_work_log_keeps_newest_entry_first(tmp_path: Path) -> None:
    db, indexer, vault = make_project_store(tmp_path)
    create_project(vault, db, indexer, name="Kawal", subfolder=True)

    append_work_log(
        vault,
        db,
        indexer,
        project="project-kawal",
        title="First session",
        goal="First goal.",
        actions=["First action."],
    )
    append_work_log(
        vault,
        db,
        indexer,
        project="Kawal",
        title="Second session",
        goal="Second goal.",
        actions=["Second action."],
        status="Active.",
    )

    body = (vault / "04-Projects" / "kawal" / "project.md").read_text(encoding="utf-8")
    assert body.count("## Work log") == 1
    assert body.index("Second session") < body.index("First session")


def test_append_work_log_rejects_unknown_project(tmp_path: Path) -> None:
    db, indexer, vault = make_project_store(tmp_path)

    with pytest.raises(ProjectError):
        append_work_log(
            vault,
            db,
            indexer,
            project="missing",
            title="No project",
            goal="This should fail.",
            actions=["Nothing."],
        )


def test_project_audit_reports_missing_worklog(tmp_path: Path) -> None:
    db, indexer, vault = make_project_store(tmp_path)
    create_project(vault, db, indexer, name="Kawal")

    audit = audit_projects(vault, db, indexer, tmp_path / "repos")
    assert any("no work log entry" in item for item in audit.incomplete)


def test_project_audit_accepts_a_complete_record(tmp_path: Path) -> None:
    db, indexer, vault = make_project_store(tmp_path)
    path = write_record(
        vault / "04-Projects" / "complete.md",
        "project-complete",
        title="Complete",
        domain="04-Projects",
        record_type="project",
        body="\n".join(
            [
                "# Complete",
                "",
                "## Objective",
                "",
                "A complete project record.",
                "",
                "## Status",
                "",
                "Active.",
                "",
                "## Architecture",
                "",
                "A local service.",
                "",
                "## Constraints",
                "",
                "Local only.",
                "",
                "## Decisions",
                "",
                "- Keep it local.",
                "",
                "## Lessons",
                "",
                "- Local is simpler.",
                "",
                "## Next milestone",
                "",
                "Ship the next slice.",
                "",
                "## Work log",
                "",
                "### 2026-12-10 — Complete",
                "",
                "- Goal. Verify the audit.",
                "- Actions.",
                "  - Wrote a complete record.",
                "- Next. Ship the next slice.",
            ]
        ),
    )
    indexer.index_path(path)

    audit = audit_projects(vault, db, indexer, tmp_path / "repos")
    assert audit.incomplete == []


def test_project_summaries_match_directory_and_report_attention(tmp_path: Path) -> None:
    db, indexer, vault = make_project_store(tmp_path)
    repo = tmp_path / "repos" / "alpha"
    repo.mkdir(parents=True)
    create_project(
        vault,
        db,
        indexer,
        name="Alpha",
        repo=str(repo),
        subfolder=True,
    )
    create_project(vault, db, indexer, name="Beta", subfolder=True)

    data = project_summaries(vault, str(repo / "src"))
    assert data["projects"] == 2
    assert data["current"] is not None
    assert data["current"]["id"] == "project-alpha"
    assert data["current"]["latest_worklog"] is None
    assert any(item["id"] == "project-alpha" for item in data["attention"])

    append_work_log(
        vault,
        db,
        indexer,
        project="alpha",
        title="Bootstrap",
        goal="Verify the summary.",
        actions=["Appended one entry."],
        status="Active.",
    )
    refreshed = project_summaries(vault, str(repo / "src"))
    assert refreshed["current"] is not None
    assert refreshed["current"]["latest_worklog"] is not None
    assert refreshed["current"]["latest_worklog_title"] == "Bootstrap"

    without_directory = project_summaries(vault)
    assert without_directory["current"] is None
