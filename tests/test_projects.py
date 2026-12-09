from __future__ import annotations

from pathlib import Path

import pytest

from server.db import Database
from server.indexer import Indexer
from server.projects import (
    ProjectError,
    audit_projects,
    create_project,
    list_projects,
)
from server.retrieval import Retriever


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
    assert db.record_count() == 1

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
