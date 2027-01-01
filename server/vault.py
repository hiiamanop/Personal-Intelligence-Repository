"""Vault parsing and record loading."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from .constants import DOMAINS, RECORD_TYPES
from .models import VaultRecord

SKIP_PARTS = {".obsidian", ".trash", "Templates", "Inbox"}


class VaultRecordError(Exception):
    """Raised when a vault file cannot be indexed."""


def should_skip(path: Path, vault: Path) -> bool:
    try:
        relative = path.resolve().relative_to(vault.resolve())
    except ValueError:
        return True
    if relative.name == "README.md":
        return True
    if any(part.startswith(".") for part in relative.parts):
        return True
    if relative.parts and relative.parts[0] in SKIP_PARTS:
        return True
    return False


def iter_markdown_files(vault: Path) -> list[Path]:
    if not vault.is_dir():
        return []
    return [path for path in sorted(vault.rglob("*.md")) if not should_skip(path, vault)]


def parse_frontmatter_text(text: str) -> tuple[dict[str, Any] | None, str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, text
    try:
        end = lines.index("---", 1)
    except ValueError as exc:
        raise VaultRecordError("unterminated YAML frontmatter") from exc
    raw = "\n".join(lines[1:end])
    data = yaml.safe_load(raw)
    if data is None:
        data = {}
    if not isinstance(data, dict):
        raise VaultRecordError("frontmatter must be a mapping")
    body = "\n".join(lines[end + 1 :]).lstrip("\n")
    return data, body


def load_record(path: Path, vault: Path) -> VaultRecord:
    if should_skip(path, vault):
        raise VaultRecordError("path is not an indexable record")

    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise VaultRecordError(f"cannot read file: {exc}") from exc

    data, body = parse_frontmatter_text(text)
    if data is None:
        raise VaultRecordError("missing YAML frontmatter")

    try:
        record = VaultRecord.model_validate(data)
    except ValidationError as exc:
        raise VaultRecordError(f"invalid frontmatter: {exc}") from exc

    if record.domain not in DOMAINS:
        raise VaultRecordError(f"unknown domain: {record.domain}")
    if record.record_type not in RECORD_TYPES:
        raise VaultRecordError(f"unknown record_type: {record.record_type}")
    if record.sensitivity == "secret":
        raise VaultRecordError("secret records are not allowed in the vault")

    relative = path.resolve().relative_to(vault.resolve()).as_posix()
    if not relative.startswith(record.domain + "/"):
        raise VaultRecordError(f"path must be under {record.domain}/")

    restricted_path = relative.startswith("07-Memory/restricted/")
    if record.sensitivity == "restricted" and not restricted_path:
        raise VaultRecordError("restricted records must live under 07-Memory/restricted/")
    if restricted_path and record.sensitivity != "restricted":
        raise VaultRecordError(
            "records under 07-Memory/restricted/ must have restricted sensitivity"
        )

    stat = path.stat()
    return record.model_copy(
        update={
            "body": body,
            "path": relative,
            "content_hash": hashlib.sha256(text.encode("utf-8")).hexdigest(),
            "mtime_ns": stat.st_mtime_ns,
            "size": stat.st_size,
        }
    )
