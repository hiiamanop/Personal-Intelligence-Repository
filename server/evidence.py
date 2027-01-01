"""Evidence retrieval, source assessment, and research references."""

from __future__ import annotations

import contextlib
import hashlib
import ipaddress
import json
import os
import re
import secrets
import socket
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Protocol
from urllib.parse import urljoin, urlparse
from xml.etree import ElementTree

import httpx
import yaml
from bs4 import BeautifulSoup

from .attribution import (
    OWNER_WRITER,
    SERVICE_WRITER,
    UNKNOWN_WRITER,
    normalize_writer,
    utc_now,
    writer_role,
)
from .db import Database
from .indexer import Indexer
from .models import (
    EvidenceFetchResponse,
    EvidenceReferenceRequest,
    EvidenceReferenceResponse,
    EvidenceResult,
    EvidenceSearchRequest,
    EvidenceSearchResponse,
)
from .provenance import EXTERNAL_REQUIRES_APPROVAL_SQL, requires_owner_approval
from .retrieval import RetrievalHit, Retriever
from .vault import VaultRecordError, load_record, parse_frontmatter_text

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)

PRIMARY_DOMAINS = {
    "fastapi.tiangolo.com",
    "docs.python.org",
    "pydantic.dev",
    "docs.pydantic.dev",
    "developer.mozilla.org",
    "docs.github.com",
    "kubernetes.io",
    "docs.docker.com",
    "sqlite.org",
    "postgresql.org",
    "docs.aws.amazon.com",
    "cloud.google.com",
    "learn.microsoft.com",
    "modelcontextprotocol.io",
    "opencode.ai",
    "arxiv.org",
    "doi.org",
    "acm.org",
    "ieee.org",
    "nature.com",
    "science.org",
}

SECONDARY_DOMAINS = {
    "reuters.com",
    "apnews.com",
    "bbc.com",
    "nytimes.com",
    "wired.com",
    "arstechnica.com",
    "theverge.com",
    "techcrunch.com",
}

COMMUNITY_DOMAINS = {
    "reddit.com",
    "stackoverflow.com",
    "news.ycombinator.com",
    "medium.com",
    "dev.to",
    "github.com",
}

ALLOWED_SOURCE_TYPES = {"primary", "secondary", "community", "unknown"}
ALLOWED_RELIABILITY = {"high", "medium", "low", "unknown"}


class EvidenceError(Exception):
    """Base evidence error."""


class EvidenceValidationError(EvidenceError):
    """The request is invalid."""


class EvidenceFetchError(EvidenceError):
    """The source could not be fetched."""


class EvidenceSearchError(EvidenceError):
    """The external search provider failed."""


@dataclass(frozen=True)
class SourceAssessment:
    source_type: str
    reliability: str
    publisher: str | None


@dataclass(frozen=True)
class SearchResult:
    title: str
    url: str
    snippet: str
    publisher: str | None
    published_at: str | None
    source_type: str
    reliability: str
    provider: str


@dataclass(frozen=True)
class FetchedDocument:
    url: str
    title: str
    text: str
    publisher: str | None
    published_at: str | None
    source_type: str
    reliability: str
    content_type: str
    truncated: bool


class SearchProvider(Protocol):
    name: str

    def search(self, query: str, max_results: int) -> list[SearchResult]: ...


def assess_source(url: str) -> SourceAssessment:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    if not host:
        return SourceAssessment("unknown", "unknown", None)

    path_parts = [part for part in parsed.path.split("/") if part]

    if host == "github.com":
        if any(part in {"issues", "discussions", "pull", "blob", "tree"} for part in path_parts[:3]):
            return SourceAssessment("community", "low", host)
        return SourceAssessment("primary", "medium", host)

    if (
        host in PRIMARY_DOMAINS
        or host.endswith(".gov")
        or host.endswith(".edu")
    ):
        return SourceAssessment("primary", "high", host)

    if host in SECONDARY_DOMAINS:
        return SourceAssessment("secondary", "medium", host)

    if host in COMMUNITY_DOMAINS:
        return SourceAssessment("community", "low", host)

    return SourceAssessment("unknown", "unknown", host)


def validate_public_url(url: str) -> str:
    try:
        parsed = urlparse(url)
        hostname = parsed.hostname
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
    except ValueError as exc:
        raise EvidenceValidationError("URL is invalid.") from exc
    if parsed.scheme not in {"http", "https"}:
        raise EvidenceValidationError("Only http and https URLs are allowed.")
    if parsed.username or parsed.password:
        raise EvidenceValidationError("URLs with credentials are not allowed.")
    if not hostname:
        raise EvidenceValidationError("URL has no hostname.")
    if port not in {80, 443}:
        raise EvidenceValidationError("Only ports 80 and 443 are allowed.")

    try:
        addresses = socket.getaddrinfo(
            hostname,
            port,
            type=socket.SOCK_STREAM,
        )
    except (socket.gaierror, UnicodeError) as exc:
        raise EvidenceValidationError(f"Cannot resolve host: {hostname}") from exc

    for address in addresses:
        ip = ipaddress.ip_address(address[4][0])
        if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
            ip = ip.ipv4_mapped
        if (
            ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_reserved
            or ip.is_multicast
            or ip.is_unspecified
        ):
            raise EvidenceValidationError(
                f"URL resolves to a non-public address: {ip}"
            )
    return url


def _meta_content(soup: BeautifulSoup, names: list[str]) -> str | None:
    for name in names:
        tag = soup.find("meta", attrs={"property": name}) or soup.find(
            "meta", attrs={"name": name}
        )
        if tag and tag.get("content"):
            return str(tag["content"]).strip()
    time_tag = soup.find("time")
    if time_tag:
        value = time_tag.get("datetime") or time_tag.get_text(" ", strip=True)
        if value:
            return str(value).strip()
    return None


def extract_document(html: str, url: str, content_type: str) -> FetchedDocument:
    assessment = assess_source(url)
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "nav", "footer", "header", "aside", "form"]):
        tag.decompose()

    og_title = soup.find("meta", attrs={"property": "og:title"})
    if og_title and og_title.get("content"):
        title = str(og_title["content"]).strip()
    elif soup.title and soup.title.string:
        title = soup.title.string.strip()
    else:
        title = url

    published_at = _meta_content(
        soup,
        [
            "article:published_time",
            "og:article:published_time",
            "datePublished",
            "date",
            "pubdate",
        ],
    )

    article = soup.find("article") or soup.find("main") or soup.body or soup
    lines = [
        line.strip()
        for line in article.get_text("\n").splitlines()
        if line.strip()
    ]
    text = "\n".join(lines)
    truncated = len(text) > 8000
    text = text[:8000]

    return FetchedDocument(
        url=url,
        title=title,
        text=text,
        publisher=assessment.publisher,
        published_at=published_at,
        source_type=assessment.source_type,
        reliability=assessment.reliability,
        content_type=content_type or "text/html",
        truncated=truncated,
    )


class BingRssProvider:
    name = "bing-rss"

    def __init__(self, client: httpx.Client | None = None) -> None:
        self.client = client or httpx.Client(
            timeout=15.0,
            follow_redirects=True,
            headers={"User-Agent": USER_AGENT},
        )

    def search(self, query: str, max_results: int) -> list[SearchResult]:
        try:
            response = self.client.get(
                "https://www.bing.com/search",
                params={"q": query, "format": "rss"},
            )
            response.raise_for_status()
            root = ElementTree.fromstring(response.text)
        except (httpx.HTTPError, ElementTree.ParseError) as exc:
            raise EvidenceSearchError(f"External search failed: {exc}") from exc

        results: list[SearchResult] = []
        for item in root.findall(".//item"):
            title = (item.findtext("title") or "").strip()
            url = (item.findtext("link") or "").strip()
            description = item.findtext("description") or ""
            if not title or not url:
                continue
            snippet = BeautifulSoup(description, "html.parser").get_text(
                " ", strip=True
            )
            assessment = assess_source(url)
            results.append(
                SearchResult(
                    title=title,
                    url=url,
                    snippet=snippet,
                    publisher=assessment.publisher,
                    published_at=(item.findtext("pubDate") or "").strip() or None,
                    source_type=assessment.source_type,
                    reliability=assessment.reliability,
                    provider=self.name,
                )
            )
            if len(results) >= max_results:
                break
        return results


class NullProvider:
    name = "none"

    def search(self, query: str, max_results: int) -> list[SearchResult]:
        raise EvidenceSearchError("No external search provider is configured.")


class EvidenceService:
    def __init__(
        self,
        vault_path: Path,
        db: Database,
        indexer: Indexer,
        retriever: Retriever,
        provider: SearchProvider | None = None,
        http_client: httpx.Client | None = None,
        auto_verify: bool = False,
    ) -> None:
        self.vault_path = Path(vault_path)
        self.db = db
        self.indexer = indexer
        self.retriever = retriever
        self.provider = provider or BingRssProvider()
        self.http_client = http_client or httpx.Client(
            timeout=15.0,
            follow_redirects=False,
            headers={"User-Agent": USER_AGENT},
        )
        self.auto_verify = auto_verify

    def search(self, request: EvidenceSearchRequest) -> EvidenceSearchResponse:
        errors: list[str] = []
        results: list[EvidenceResult] = []
        seen_urls: set[str] = set()

        if request.include_local:
            local_hits = self.retriever.search(
                request.query,
                domains=["08-Evidence"],
                limit=request.max_results,
                fallback=False,
            )
            for hit in local_hits:
                url = hit.sources[0] if hit.sources else ""
                if url and url in seen_urls:
                    continue
                if url:
                    seen_urls.add(url)
                results.append(self._local_result(hit, url))

        try:
            external = self.provider.search(request.query, request.max_results)
        except EvidenceError as exc:
            errors.append(str(exc))
            external = []

        if not external:
            errors.append("No external results found.")

        for result in external:
            if result.url in seen_urls:
                continue
            seen_urls.add(result.url)
            results.append(
                EvidenceResult(
                    title=result.title,
                    url=result.url,
                    snippet=result.snippet,
                    source_type=result.source_type,
                    reliability=result.reliability,
                    publisher=result.publisher,
                    published_at=result.published_at,
                    provider=result.provider,
                    origin="external",
                )
            )

        limit = max(request.max_results, 1) * 2
        return EvidenceSearchResponse(
            query=request.query,
            count=min(len(results), limit),
            results=results[:limit],
            errors=errors,
        )

    def fetch(self, url: str) -> EvidenceFetchResponse:
        validate_public_url(url)
        response = self._safe_get(url)
        content_type = response.headers.get("content-type", "").lower()
        if "html" in content_type or "xml" in content_type:
            document = extract_document(response.text, url, content_type)
        elif "text/plain" in content_type:
            text = response.text
            assessment = assess_source(url)
            document = FetchedDocument(
                url=url,
                title=url,
                text=text[:8000],
                publisher=assessment.publisher,
                published_at=None,
                source_type=assessment.source_type,
                reliability=assessment.reliability,
                content_type=content_type,
                truncated=len(text) > 8000,
            )
        else:
            raise EvidenceFetchError(
                f"Unsupported content type for evidence extraction: {content_type or 'unknown'}"
            )
        return EvidenceFetchResponse(
            url=document.url,
            title=document.title,
            text=document.text,
            publisher=document.publisher,
            published_at=document.published_at,
            source_type=document.source_type,
            reliability=document.reliability,
            content_type=document.content_type,
            truncated=document.truncated,
        )

    def save_reference(
        self,
        request: EvidenceReferenceRequest,
        writer: str = UNKNOWN_WRITER,
    ) -> EvidenceReferenceResponse:
        validate_public_url(request.url)
        assessment = assess_source(request.url)
        source_type = request.source_type or assessment.source_type
        reliability = request.reliability or assessment.reliability
        if source_type not in ALLOWED_SOURCE_TYPES:
            source_type = assessment.source_type
        if reliability not in ALLOWED_RELIABILITY:
            reliability = assessment.reliability
        publisher = request.publisher or assessment.publisher

        record_id = self._new_record_id(request.title)
        path = self.vault_path / "08-Evidence" / f"{record_id}.md"
        if path.exists():
            raise EvidenceValidationError(f"Evidence file already exists: {path}")

        today = date.today().isoformat()
        now = utc_now()
        writer = normalize_writer(writer)
        tags = list(dict.fromkeys(["evidence", source_type, *request.tags]))
        auto_verified = self.auto_verify
        confidence = "confirmed" if auto_verified else "unverified"
        verification = "verified-by-owner" if auto_verified else "retrieved-source"
        frontmatter = {
            "id": record_id,
            "title": request.title,
            "domain": "08-Evidence",
            "record_type": "evidence",
            "confidence": confidence,
            "verification": verification,
            "created": today,
            "created_by": writer,
            "created_at": now,
            "updated": today,
            "updated_by": writer,
            "updated_at": now,
            "last_verified": today,
            "review_after": None,
            "sensitivity": "general",
            "sources": [request.url],
            "related": request.related,
            "tags": tags,
            "version": 1,
        }
        body_parts = [
            "# Claim",
            request.claim.strip() or request.title,
            "",
            "# Source",
            f"- Title {request.title}",
            f"- Publisher {publisher or 'unknown'}",
            f"- URL {request.url}",
            f"- Published {request.published_at or 'unknown'}",
            f"- Retrieved {today}",
            "",
            "# Finding",
            request.finding.strip(),
            "",
            "# Reliability",
            f"- Source type {source_type}",
            f"- Reliability {reliability}",
        ]
        if request.interpretation.strip():
            body_parts.extend(["", "# Interpretation", request.interpretation.strip()])
        if request.notes.strip():
            body_parts.extend(["", "# Notes", request.notes.strip()])
        text = (
            "---\n"
            + yaml.safe_dump(frontmatter, sort_keys=False, allow_unicode=True)
            + "---\n\n"
            + "\n".join(body_parts)
            + "\n"
        )

        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_name(path.name + ".tmp")
        temporary.write_text(text, encoding="utf-8")
        os.replace(temporary, path)

        try:
            indexed = self.indexer.index_path(path)
        except Exception:
            path.unlink(missing_ok=True)
            raise
        if not indexed:
            path.unlink(missing_ok=True)
            raise EvidenceError("The evidence record failed validation and was not indexed.")

        retrieved_at = datetime.now(timezone.utc).isoformat()
        content_hash = hashlib.sha256(
            (request.url + request.finding).encode("utf-8")
        ).hexdigest()
        with self.db.connect() as connection:
            connection.execute(
                """
                INSERT OR REPLACE INTO evidence (
                    id, record_id, title, url, publisher, published_at,
                    retrieved_at, excerpt, source_type, reliability,
                    verification, content_hash
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record_id,
                    record_id,
                    request.title,
                    request.url,
                    publisher,
                    request.published_at,
                    retrieved_at,
                    request.finding[:2000],
                    source_type,
                    reliability,
                    verification,
                    content_hash,
                ),
            )
            connection.commit()

        self.db.log_event(
            "evidence_saved",
            record_id,
            writer_role(writer),
            json.dumps(
                {
                    "title": request.title,
                    "url": request.url,
                    "source_type": source_type,
                    "reliability": reliability,
                    "writer": writer,
                },
                ensure_ascii=False,
            ),
        )
        if auto_verified:
            self.db.log_event(
                "evidence_verified",
                record_id,
                "configuration",
                json.dumps(
                    {
                        "path": path.relative_to(self.vault_path).as_posix(),
                        "version": 1,
                        "note": "Auto-approved by local configuration",
                        "auto_approved": True,
                        "writer": writer,
                    },
                    ensure_ascii=False,
                ),
            )
        return EvidenceReferenceResponse(
            record_id=record_id,
            path=path.relative_to(self.vault_path).as_posix(),
            source_type=source_type,
            reliability=reliability,
        )

    def get_record(self, record_id: str) -> RetrievalHit | None:
        hit = self.retriever.get_record(record_id)
        if hit is None or hit.domain != "08-Evidence":
            return None
        return hit

    def list_recent(self, limit: int = 20) -> list[RetrievalHit]:
        return self.retriever.recent(domains=["08-Evidence"], limit=limit)

    def list_pending_verification(self, limit: int = 50) -> list[RetrievalHit]:
        safe_limit = max(1, min(limit, 200))
        with self.db.connect() as connection:
            rows = connection.execute(
                "SELECT r.id FROM records r WHERE r.domain = '08-Evidence' "
                f"AND {EXTERNAL_REQUIRES_APPROVAL_SQL} "
                "ORDER BY r.updated DESC, r.id ASC LIMIT ?",
                (safe_limit,),
            ).fetchall()
        hits: list[RetrievalHit] = []
        for row in rows:
            hit = self.retriever.get_record(row["id"])
            if hit is not None:
                hits.append(hit)
        return hits

    def verify_reference(
        self,
        record_id: str,
        note: str = "",
        actor: str | None = None,
        writer: str = OWNER_WRITER,
    ) -> RetrievalHit:
        writer = normalize_writer(writer, default=OWNER_WRITER)
        if actor is None:
            actor = writer_role(writer)
        with self.db.connect() as connection:
            row = connection.execute(
                "SELECT path FROM records WHERE id = ?",
                (record_id,),
            ).fetchone()
        if not row:
            raise EvidenceValidationError(f"Evidence record not found: {record_id}")
        path = (self.vault_path / row["path"]).resolve()
        vault_root = self.vault_path.resolve()
        if not path.is_relative_to(vault_root) or not path.is_relative_to(
            vault_root / "08-Evidence"
        ):
            raise EvidenceValidationError(
                f"Record is not under 08-Evidence: {record_id}"
            )
        if not path.is_file():
            raise EvidenceValidationError(f"Evidence file not found: {record_id}")
        try:
            record = load_record(path, self.vault_path)
        except VaultRecordError as exc:
            raise EvidenceValidationError(str(exc)) from exc
        if record.record_type != "evidence":
            raise EvidenceValidationError(f"Record is not evidence: {record_id}")
        if not requires_owner_approval(
            record.record_type,
            record.confidence,
            record.verification,
        ):
            raise EvidenceValidationError(
                "Evidence record is already approved for automatic context."
            )

        original = path.read_text(encoding="utf-8")
        try:
            data, body = parse_frontmatter_text(original)
        except VaultRecordError as exc:
            raise EvidenceValidationError(str(exc)) from exc
        if data is None:
            raise EvidenceValidationError("Evidence record has no frontmatter.")
        today = date.today().isoformat()
        now = utc_now()
        previous_confidence = str(data.get("confidence") or "")
        previous_verification = str(data.get("verification") or "")
        version = int(data.get("version", 1) or 1) + 1
        data.update(
            {
                "confidence": "confirmed",
                "verification": "verified-by-owner",
                "updated": today,
                "updated_by": writer,
                "updated_at": now,
                "last_verified": today,
                "version": version,
            }
        )
        text = (
            "---\n"
            + yaml.safe_dump(data, sort_keys=False, allow_unicode=True)
            + "---\n\n"
            + body.rstrip()
            + "\n"
        )
        temporary = path.with_name(path.name + ".tmp")
        temporary.write_text(text, encoding="utf-8")
        os.replace(temporary, path)
        try:
            indexed = self.indexer.index_path(path)
        except Exception:
            path.write_text(original, encoding="utf-8")
            with contextlib.suppress(Exception):
                self.indexer.index_path(path)
            raise
        if not indexed:
            path.write_text(original, encoding="utf-8")
            with contextlib.suppress(Exception):
                self.indexer.index_path(path)
            raise EvidenceError("Evidence record failed validation after verification.")

        with self.db.connect() as connection:
            connection.execute(
                "UPDATE evidence SET verification = ? WHERE record_id = ?",
                ("verified-by-owner", record_id),
            )
            connection.commit()
        self.db.log_event(
            "evidence_verified",
            record_id,
            actor,
            json.dumps(
                {
                    "path": record.path,
                    "version": version,
                    "note": note,
                    "previous_confidence": previous_confidence,
                    "previous_verification": previous_verification,
                    "writer": writer,
                },
                ensure_ascii=False,
            ),
        )
        hit = self.retriever.get_record(record_id)
        if hit is None:
            raise EvidenceError("Approved evidence record could not be read back.")
        return hit

    def auto_verify_pending(
        self, note: str = "Auto-approved by local configuration"
    ) -> list[RetrievalHit]:
        verified: list[RetrievalHit] = []
        for hit in self.list_pending_verification(limit=200):
            verified.append(
                self.verify_reference(
                    hit.id,
                    note=note,
                    actor="configuration",
                    writer=SERVICE_WRITER,
                )
            )
        return verified

    def _safe_get(self, url: str) -> httpx.Response:
        current = url
        for _ in range(6):
            validate_public_url(current)
            try:
                response = self.http_client.get(current)
            except httpx.HTTPError as exc:
                raise EvidenceFetchError(f"Could not fetch source: {exc}") from exc
            if response.is_redirect:
                location = response.headers.get("location")
                if not location:
                    raise EvidenceFetchError("Redirect without a location.")
                current = urljoin(current, location)
                continue
            try:
                response.raise_for_status()
            except httpx.HTTPStatusError as exc:
                raise EvidenceFetchError(
                    f"Source returned HTTP {response.status_code}."
                ) from exc
            return response
        raise EvidenceFetchError("Too many redirects.")

    def _local_result(self, hit: RetrievalHit, url: str) -> EvidenceResult:
        return EvidenceResult(
            title=hit.title,
            url=url,
            snippet=hit.content[:300],
            source_type="stored-evidence",
            reliability="stored",
            publisher=None,
            published_at=hit.updated.isoformat() if hit.updated else None,
            provider="local",
            origin="local",
            record_id=hit.id,
        )

    def _new_record_id(self, title: str) -> str:
        base = self._slug(title)
        for _ in range(5):
            record_id = f"evidence-{base}-{secrets.token_hex(3)}"
            if self.retriever.get_record(record_id) is None:
                return record_id
        raise EvidenceError("Could not generate a unique evidence id.")

    @staticmethod
    def _slug(text: str) -> str:
        slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
        return (slug or "source")[:60].strip("-")
