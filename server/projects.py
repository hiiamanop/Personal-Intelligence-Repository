"""Project record creation for the PIR vault."""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import yaml

from .db import Database
from .indexer import Indexer

ID_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SLUG_PATTERN = re.compile(r"[^a-z0-9]+")


class ProjectError(Exception):
    """Raised when a project record cannot be created."""


@dataclass(frozen=True)
class ProjectResult:
    record_id: str
    path: str
    subfolder: bool
    dashboard_link: str


def slugify(text: str) -> str:
    slug = SLUG_PATTERN.sub("-", text.lower()).strip("-")
    return (slug or "project")[:60].strip("-")


def create_project(
    vault_path: Path,
    db: Database,
    indexer: Indexer,
    name: str,
    description: str = "",
    project_id: str | None = None,
    subfolder: bool = False,
) -> ProjectResult:
    name = name.strip()
    if not name:
        raise ProjectError("Project name is required.")

    slug = slugify(name)
    record_id = project_id or f"project-{slug}"
    if not ID_PATTERN.fullmatch(record_id):
        raise ProjectError("Project id must be lowercase kebab case.")

    if subfolder:
        path = vault_path / "04-Projects" / slug / "project.md"
    else:
        path = vault_path / "04-Projects" / f"{record_id}.md"

    if path.exists():
        raise ProjectError(f"Project file already exists: {path}")

    with db.connect() as connection:
        existing = connection.execute(
            "SELECT id FROM records WHERE id = ?", (record_id,)
        ).fetchone()
    if existing:
        raise ProjectError(f"Project record already exists: {record_id}")

    today = date.today().isoformat()
    frontmatter = {
        "id": record_id,
        "title": name,
        "domain": "04-Projects",
        "record_type": "project",
        "confidence": "confirmed",
        "verification": "verified-by-owner",
        "created": today,
        "updated": today,
        "last_verified": today,
        "review_after": None,
        "sensitivity": "private",
        "sources": ["cli:project-new"],
        "related": [],
        "tags": ["project"],
        "version": 1,
    }
    objective = description.strip() or "Define the project objective."
    body = "\n".join(
        [
            f"# {name}",
            "",
            "## Objective",
            "",
            objective,
            "",
            "## Status",
            "",
            "New project. No work started yet.",
            "",
            "## Architecture",
            "",
            "Define the important components and decisions.",
            "",
            "## Constraints",
            "",
            "List the technical, organizational, or personal constraints.",
            "",
            "## Decisions",
            "",
            "- None yet.",
            "",
            "## Lessons",
            "",
            "- None yet.",
            "",
            "## Next milestone",
            "",
            "Define the first milestone and its acceptance criteria.",
            "",
        ]
    )
    text = (
        "---\n"
        + yaml.safe_dump(frontmatter, sort_keys=False, allow_unicode=True)
        + "---\n\n"
        + body
    )

    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(text, encoding="utf-8")
    os.replace(temporary, path)

    try:
        indexed = indexer.index_path(path)
    except Exception:
        path.unlink(missing_ok=True)
        raise
    if not indexed:
        path.unlink(missing_ok=True)
        raise ProjectError("The project record failed validation and was not indexed.")

    db.log_event(
        "project_created",
        record_id,
        "owner",
        json.dumps(
            {
                "name": name,
                "path": path.relative_to(vault_path).as_posix(),
            },
            ensure_ascii=False,
        ),
    )
    return ProjectResult(
        record_id=record_id,
        path=path.relative_to(vault_path).as_posix(),
        subfolder=subfolder,
        dashboard_link=f"[[{path.relative_to(vault_path).with_suffix('').as_posix()}]]",
    )
