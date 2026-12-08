"""Thin stdio MCP bridge to the local PIR HTTP API."""

from __future__ import annotations

import logging
import sys
import time
from typing import Any

import httpx

from .auth import read_token
from .config import get_settings
from .mcp_tools import build_mcp_server

logger = logging.getLogger("pir.mcp_bridge")


class HttpBackend:
    def __init__(
        self,
        base_url: str,
        token: str,
        client: httpx.Client | None = None,
    ) -> None:
        self.client = client or httpx.Client(base_url=base_url, timeout=15.0)
        self.token = token

    def search(
        self,
        query: str,
        domains: list[str],
        limit: int,
        include_restricted: bool,
        tool: str,
    ) -> list[dict[str, Any]]:
        payload = {
            "query": query,
            "domains": domains,
            "limit": limit,
            "include_restricted": include_restricted,
        }
        response = self._post("/retrieve", payload, tool)
        return response.json()["records"]

    def get_record(
        self,
        record_id: str,
        include_restricted: bool,
        tool: str,
    ) -> dict[str, Any] | None:
        response = self._get(
            f"/records/{record_id}",
            {"include_restricted": str(include_restricted).lower()},
            tool,
        )
        if response.status_code == 404:
            return None
        response.raise_for_status()
        return response.json()["record"]

    def list_domain(self, domain: str, limit: int, tool: str) -> list[dict[str, Any]]:
        response = self._get(
            "/records",
            {"domain": domain, "limit": str(limit)},
            tool,
        )
        response.raise_for_status()
        return response.json()["records"]

    def _headers(self, tool: str) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.token}",
            "X-PIR-Tool": tool,
        }

    def _post(self, path: str, payload: dict[str, Any], tool: str) -> httpx.Response:
        return self._request("POST", path, tool, json=payload)

    def _get(
        self,
        path: str,
        params: dict[str, str],
        tool: str,
    ) -> httpx.Response:
        return self._request("GET", path, tool, params=params)

    def _request(
        self,
        method: str,
        path: str,
        tool: str,
        **kwargs: Any,
    ) -> httpx.Response:
        last_error: Exception | None = None
        for attempt in range(3):
            try:
                response = self.client.request(
                    method,
                    path,
                    headers=self._headers(tool),
                    **kwargs,
                )
                return response
            except httpx.TransportError as exc:
                last_error = exc
                if attempt < 2:
                    time.sleep(0.5)
        raise RuntimeError(f"PIR service is unreachable: {last_error}")


def wait_for_token(timeout: float = 15.0) -> str:
    settings = get_settings()
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            return read_token(settings)
        except RuntimeError:
            time.sleep(0.5)
    raise RuntimeError("PIR API token not found. Start the PIR service first.")


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        stream=sys.stderr,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    try:
        token = wait_for_token()
    except RuntimeError as exc:
        logger.error("%s", exc)
        return 1

    settings = get_settings()
    backend = HttpBackend(
        base_url=f"http://{settings.host}:{settings.port}",
        token=token,
    )
    mcp = build_mcp_server(backend, name="PIR Stdio Bridge")
    mcp.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
