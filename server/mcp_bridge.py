"""Thin stdio MCP bridge to the local PIR HTTP API."""

from __future__ import annotations

import logging
import os
import sys
import time
from typing import Any
from urllib.parse import quote

import httpx

from .attribution import UNKNOWN_WRITER, normalize_writer
from .auth import TokenInfo, read_token_info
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

    def propose_memory(
        self, payload: dict[str, Any], tool: str, writer: str = UNKNOWN_WRITER
    ) -> dict[str, Any]:
        response = self._post("/memory/candidates", payload, tool, writer=writer)
        response.raise_for_status()
        return response.json()

    def submit_feedback(
        self, payload: dict[str, Any], tool: str, writer: str = UNKNOWN_WRITER
    ) -> dict[str, Any]:
        response = self._post("/memory/feedback", payload, tool, writer=writer)
        response.raise_for_status()
        return response.json()

    def list_candidates(
        self,
        status: str | None,
        limit: int,
        tool: str,
    ) -> list[dict[str, Any]]:
        params = {"limit": str(limit)}
        if status:
            params["status"] = status
        response = self._get("/memory/candidates", params, tool)
        response.raise_for_status()
        return response.json()["candidates"]

    def get_history(
        self, limit: int, tool: str, include_restricted: bool = True
    ) -> list[dict[str, Any]]:
        response = self._get(
            "/memory/history",
            {"limit": str(limit)},
            tool,
        )
        response.raise_for_status()
        return response.json()["events"]

    def search_evidence(
        self,
        query: str,
        max_results: int,
        include_local: bool,
        tool: str,
    ) -> dict[str, Any]:
        response = self._post(
            "/evidence/search",
            {
                "query": query,
                "max_results": max_results,
                "include_local": include_local,
            },
            tool,
        )
        response.raise_for_status()
        return response.json()

    def fetch_evidence(self, url: str, tool: str) -> dict[str, Any]:
        response = self._post("/evidence/fetch", {"url": url}, tool)
        response.raise_for_status()
        return response.json()

    def get_evidence_record(
        self,
        record_id: str,
        tool: str,
    ) -> dict[str, Any] | None:
        response = self._get(f"/evidence/{record_id}", {}, tool)
        if response.status_code == 404:
            return None
        response.raise_for_status()
        return response.json()["record"]

    def save_evidence(
        self, payload: dict[str, Any], tool: str, writer: str = UNKNOWN_WRITER
    ) -> dict[str, Any]:
        response = self._post("/evidence/references", payload, tool, writer=writer)
        response.raise_for_status()
        return response.json()

    def create_project(
        self, payload: dict[str, Any], tool: str, writer: str = UNKNOWN_WRITER
    ) -> dict[str, Any]:
        response = self._post("/projects", payload, tool, writer=writer)
        response.raise_for_status()
        return response.json()

    def append_work_log(
        self, payload: dict[str, Any], tool: str, writer: str = UNKNOWN_WRITER
    ) -> dict[str, Any]:
        request = dict(payload)
        project = str(request.pop("project"))
        response = self._post(
            f"/projects/{quote(project, safe='')}/log",
            request,
            tool,
            writer=writer,
        )
        response.raise_for_status()
        return response.json()

    def capture_note(
        self, payload: dict[str, Any], tool: str, writer: str = UNKNOWN_WRITER
    ) -> dict[str, Any]:
        response = self._post("/capture/note", payload, tool, writer=writer)
        response.raise_for_status()
        return response.json()

    def capture_inbox(
        self, payload: dict[str, Any], tool: str, writer: str = UNKNOWN_WRITER
    ) -> dict[str, Any]:
        response = self._post("/capture/inbox", payload, tool, writer=writer)
        response.raise_for_status()
        return response.json()

    def capture_status(self, tool: str) -> dict[str, Any]:
        response = self._get("/capture/status", {}, tool)
        response.raise_for_status()
        return response.json()

    def _headers(self, tool: str, writer: str | None = None) -> dict[str, str]:
        headers = {
            "Authorization": f"Bearer {self.token}",
            "X-PIR-Tool": tool,
        }
        if writer:
            headers["X-PIR-Agent"] = normalize_writer(writer)
        return headers

    def _post(
        self,
        path: str,
        payload: dict[str, Any],
        tool: str,
        writer: str | None = None,
    ) -> httpx.Response:
        return self._request("POST", path, tool, writer=writer, json=payload)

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
        writer: str | None = None,
        **kwargs: Any,
    ) -> httpx.Response:
        last_error: Exception | None = None
        for attempt in range(3):
            try:
                return self.client.request(
                    method,
                    path,
                    headers=self._headers(tool, writer),
                    **kwargs,
                )
            except httpx.TransportError as exc:
                last_error = exc
                if attempt < 2:
                    time.sleep(0.5)
        raise RuntimeError(f"PIR service is unreachable: {last_error}")


def wait_for_token(timeout: float = 15.0) -> TokenInfo:
    settings = get_settings()
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            return read_token_info(settings)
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
        token_info = wait_for_token()
    except RuntimeError as exc:
        logger.error("%s", exc)
        return 1

    settings = get_settings()
    backend = HttpBackend(
        base_url=f"http://{settings.host}:{settings.port}",
        token=token_info.token,
    )
    mcp = build_mcp_server(
        backend,
        scopes=set(token_info.scopes),
        name="PIR Stdio Bridge",
        agent_override=os.environ.get("PIR_AGENT_NAME"),
    )
    mcp.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
