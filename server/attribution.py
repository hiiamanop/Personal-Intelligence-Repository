"""Writer identity and UTC timestamp helpers for record provenance."""

from __future__ import annotations

import re
from datetime import date, datetime, timezone
from typing import Any

OWNER_WRITER = "owner"
SERVICE_WRITER = "service"
UNKNOWN_WRITER = "agent:unknown"
MAX_WRITER_LENGTH = 120

_CONTROL = re.compile(r"[\x00-\x1f\x7f]")
_NON_ASCII = re.compile(r"[^\x20-\x7e]")
_SPACE = re.compile(r"\s+")


def utc_now() -> str:
    return (
        datetime.now(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


def normalize_timestamp(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, date):
        parsed = datetime(
            value.year,
            value.month,
            value.day,
            tzinfo=timezone.utc,
        )
    elif isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        except ValueError:
            return None
    else:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return (
        parsed.astimezone(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


def normalize_writer(value: Any, default: str = UNKNOWN_WRITER) -> str:
    text = _CONTROL.sub(" ", str(value or ""))
    text = _NON_ASCII.sub("-", text)
    text = _SPACE.sub(" ", text).strip()
    if not text:
        return default
    return text[:MAX_WRITER_LENGTH].rstrip()


def canonical_writer(value: Any, default: str = UNKNOWN_WRITER) -> str:
    text = normalize_writer(value, default="")
    if not text:
        return default
    if text in {OWNER_WRITER, SERVICE_WRITER} or text.startswith("agent:"):
        return normalize_writer(text)
    return normalize_writer(f"agent:{text}")


def agent_writer(name: Any, version: Any = None) -> str:
    clean_name = normalize_writer(name, default="")
    if not clean_name:
        return UNKNOWN_WRITER
    if not clean_name.startswith("agent:"):
        clean_name = f"agent:{clean_name}"
    clean_version = normalize_writer(version, default="")
    if clean_version:
        return normalize_writer(f"{clean_name}/{clean_version}")
    return clean_name


def mcp_writer(ctx: Any, agent_override: str | None = None) -> str:
    override = canonical_writer(agent_override, default="")
    if override:
        return override
    info = None
    try:
        params = ctx.session.client_params
        info = params.client_info if params is not None else None
    except Exception:
        info = None
    if info is None:
        return UNKNOWN_WRITER
    return agent_writer(getattr(info, "name", None), getattr(info, "version", None))


def request_actor(request: Any) -> str:
    return "agent" if request.headers.get("x-pir-tool") else OWNER_WRITER


def request_writer(request: Any) -> str:
    header = normalize_writer(request.headers.get("x-pir-agent"), default="")
    if header:
        return canonical_writer(header)
    if request.headers.get("x-pir-tool"):
        return UNKNOWN_WRITER
    return OWNER_WRITER


def writer_role(writer: str) -> str:
    if writer == OWNER_WRITER:
        return "owner"
    if writer == SERVICE_WRITER:
        return "service"
    return "agent"
