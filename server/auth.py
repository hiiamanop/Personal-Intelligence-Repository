"""Local bearer-token authentication and scope metadata."""

from __future__ import annotations

import json
import secrets
from dataclasses import dataclass
from pathlib import Path

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from .config import Settings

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
    def __init__(self, app: ASGIApp, token: str) -> None:
        self.app = app
        self.token = token

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or not self._protected(scope.get("path", "")):
            await self.app(scope, receive, send)
            return

        headers = dict(scope.get("headers", []))
        authorization = headers.get(b"authorization", b"").decode("latin-1")
        expected = f"Bearer {self.token}"
        if not secrets.compare_digest(authorization, expected):
            response = JSONResponse(
                {"detail": "unauthorized"},
                status_code=401,
                headers={"WWW-Authenticate": "Bearer"},
            )
            await response(scope, receive, send)
            return

        await self.app(scope, receive, send)

    @staticmethod
    def _protected(path: str) -> bool:
        return any(
            path == prefix or path.startswith(prefix + "/")
            for prefix in PROTECTED_PREFIXES
        )
