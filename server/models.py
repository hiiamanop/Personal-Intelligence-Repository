"""API and internal data models."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Confidence = Literal["confirmed", "observed", "hypothesis", "unverified"]
Sensitivity = Literal["general", "private", "restricted", "secret"]


class VaultRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    title: str
    domain: str
    record_type: str
    confidence: Confidence
    verification: str
    created: date | None = None
    updated: date | None = None
    last_verified: date | None = None
    review_after: date | None = None
    sensitivity: Sensitivity
    sources: list[str] = Field(default_factory=list)
    related: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    version: int = 1

    body: str = ""
    path: str = ""
    content_hash: str = ""
    mtime_ns: int = 0
    size: int = 0


class RetrievalRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    domains: list[str] = Field(default_factory=list)
    limit: int = Field(default=10, ge=1, le=50)
    include_restricted: bool = False


class RetrievalHit(BaseModel):
    id: str
    title: str
    domain: str
    record_type: str
    confidence: Confidence
    sensitivity: Sensitivity
    verification: str
    sources: list[str] = Field(default_factory=list)
    related: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    updated: date | None = None
    path: str
    content: str
    score: float | None = None


class RetrievalResponse(BaseModel):
    query: str
    count: int
    records: list[RetrievalHit]
    generated_at: datetime


class RecordsResponse(BaseModel):
    count: int
    records: list[RetrievalHit]


class HealthResponse(BaseModel):
    status: str
    vault_path: str
    db_path: str
    record_count: int
    watcher_running: bool
    mcp_ready: bool
    last_indexed_at: str | None
    version: str


class ReindexResponse(BaseModel):
    files_seen: int
    indexed: int
    unchanged: int
    deleted: int
    errors: list[str]
    last_indexed_at: str | None


class RecordResponse(BaseModel):
    record: RetrievalHit
