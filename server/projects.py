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
from .vault import parse_frontmatter_text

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
    repo: str | None = None


@dataclass(frozen=True)
class ProjectAuditResult:
    root: str
    repositories: list[str]
    recorded: list[str]
    missing: list[str]
    created: list[str]
    errors: list[str]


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
    repo: str | None = None,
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
        "repo": repo,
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
        repo=repo,
    )


def list_projects(db: Database, limit: int = 100) -> list[dict]:
    with db.connect() as connection:
        rows = connection.execute(
            """
            SELECT id, title, path, updated
            FROM records
            WHERE domain = '04-Projects' AND record_type = 'project'
            ORDER BY updated DESC, title ASC
            LIMIT ?
            """,
            (max(1, min(limit, 500)),),
        ).fetchall()
    return [dict(row) for row in rows]


def scan_repositories(root: Path) -> list[Path]:
    root = root.expanduser()
    if not root.is_dir():
        return []
    return sorted(
        child
        for child in root.iterdir()
        if child.is_dir() and not child.name.startswith(".") and (child / ".git").exists()
    )


def _project_records(vault_path: Path) -> list[dict]:
    records: list[dict] = []
    projects = vault_path / "04-Projects"
    if not projects.is_dir():
        return records
    for path in sorted(projects.rglob("*.md")):
        if path.name == "README.md":
            continue
        try:
            data, _ = parse_frontmatter_text(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(data, dict):
            continue
        if data.get("domain") != "04-Projects" or data.get("record_type") != "project":
            continue
        records.append(
            {
                "id": data.get("id"),
                "title": data.get("title"),
                "path": path.relative_to(vault_path).as_posix(),
                "repo": data.get("repo"),
            }
        )
    return records


def audit_projects(
    vault_path: Path,
    db: Database,
    indexer: Indexer,
    root: Path,
    fix: bool = False,
    subfolder: bool = False,
) -> ProjectAuditResult:
    repositories = scan_repositories(root)
    records = _project_records(vault_path)
    recorded = [
        str(Path(str(record["repo"])).expanduser().resolve())
        for record in records
        if record.get("repo")
    ]
    known = set(recorded)
    missing = [
        str(repository.resolve())
        for repository in repositories
        if str(repository.resolve()) not in known
    ]

    created: list[str] = []
    errors: list[str] = []
    if fix:
        for repository in repositories:
            if str(repository.resolve()) in known:
                continue
            title = repository.name.replace("-", " ").replace("_", " ").title()
            try:
                result = create_project(
                    vault_path,
                    db,
                    indexer,
                    name=title,
                    description=f"Project record created by audit for {repository}.",
                    repo=str(repository),
                    subfolder=subfolder,
                )
                created.append(result.record_id)
            except ProjectError as exc:
                errors.append(f"{repository}: {exc}")

    return ProjectAuditResult(
        root=str(root.expanduser().resolve()),
        repositories=[str(repository.resolve()) for repository in repositories],
        recorded=sorted(set(recorded)),
        missing=missing,
        created=created,
        errors=errors,
    )
