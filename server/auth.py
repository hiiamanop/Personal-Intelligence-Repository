"""Local bearer-token authentication and scope metadata."""

from __future__ import annotations

import json
import logging
import secrets
from dataclasses import dataclass
from pathlib import Path

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from .config import Settings
from .db import Database

logger = logging.getLogger(__name__)

PROTECTED_PREFIXES = (
    "/retrieve",
    "/records",
    "/reindex",
    "/mcp",
    "/memory",
    "/feedback",
    "/evidence",
    "/projects",
    "/capture",
)
DEFAULT_SCOPES = frozenset({"read", "write"})


@dataclass(frozen=True)
class TokenInfo:
    token: str
    scopes: frozenset[str]


def token_path(settings: Settings) -> Path:
    return settings.db_path.parent / "api_token"


def _parse_token_content(content: str) -> TokenInfo:
    content = content.strip()
    if not content:
        raise RuntimeError("PIR API token file is empty.")
    if content.startswith("{"):
        data = json.loads(content)
        token = str(data.get("token", "")).strip()
        if not token:
            raise RuntimeError("PIR API token file has no token field.")
        scopes = frozenset(str(scope) for scope in data.get("scopes", DEFAULT_SCOPES))
        return TokenInfo(token=token, scopes=scopes or DEFAULT_SCOPES)
    return TokenInfo(token=content, scopes=DEFAULT_SCOPES)


def load_or_create_token(settings: Settings) -> TokenInfo:
    if settings.api_token:
        return TokenInfo(token=settings.api_token, scopes=DEFAULT_SCOPES)

    path = token_path(settings)
    if path.exists():
        return _parse_token_content(path.read_text(encoding="utf-8"))

    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        path.parent.chmod(0o700)
    except OSError:
        pass

    token = secrets.token_urlsafe(32)
    path.write_text(token, encoding="utf-8")
    path.chmod(0o600)
    return TokenInfo(token=token, scopes=DEFAULT_SCOPES)


def read_token_info(settings: Settings) -> TokenInfo:
    if settings.api_token:
        return TokenInfo(token=settings.api_token, scopes=DEFAULT_SCOPES)

    path = token_path(settings)
    if not path.exists():
        raise RuntimeError("PIR API token not found. Start the PIR service first.")
    return _parse_token_content(path.read_text(encoding="utf-8"))


def read_token(settings: Settings) -> str:
    return read_token_info(settings).token


class BearerAuthMiddleware:
    def __init__(
        self,
        app: ASGIApp,
        token: str,
        scopes: frozenset[str] = DEFAULT_SCOPES,
        db: Database | None = None,
    ) -> None:
        self.app = app
        self.token = token
        self.scopes = frozenset(scopes)
        self.db = db

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        path = scope.get("path", "")
        if scope["type"] != "http" or not self._protected(path):
            await self.app(scope, receive, send)
            return

        method = scope.get("method", "GET")
        headers = dict(scope.get("headers", []))
        authorization = headers.get(b"authorization", b"").decode("latin-1")
        expected = f"Bearer {self.token}"
        if not secrets.compare_digest(authorization, expected):
            self._audit("auth_failed", "anonymous", path, method)
            response = JSONResponse(
                {"detail": "unauthorized"},
                status_code=401,
                headers={"WWW-Authenticate": "Bearer"},
            )
            await response(scope, receive, send)
            return

        state = scope.get("state")
        if not isinstance(state, dict):
            state = {}
            scope["state"] = state
        state["pir_scopes"] = self.scopes
        self._audit("auth_succeeded", "authenticated", path, method)
        await self.app(scope, receive, send)

    def _audit(self, event_type: str, actor: str, path: str, method: str) -> None:
        if self.db is None:
            return
        try:
            self.db.log_event(
                event_type,
                None,
                actor,
                json.dumps({"path": path[:500], "method": method[:20]}),
            )
        except Exception:
            logger.exception("failed to write auth audit event")

    @staticmethod
    def _protected(path: str) -> bool:
        return any(
            path == prefix or path.startswith(prefix + "/")
            for prefix in PROTECTED_PREFIXES
        )
