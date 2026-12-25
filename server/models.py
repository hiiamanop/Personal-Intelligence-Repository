"""API and internal data models."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Confidence = Literal["confirmed", "observed", "hypothesis", "unverified"]
Sensitivity = Literal["general", "private", "restricted", "secret"]
RecordStatus = Literal["active", "deprecated"]


class VaultRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    title: str
    domain: str
    record_type: str
    confidence: Confidence
    verification: str
    status: RecordStatus = "active"
    supersedes: str | None = None
    superseded_by: str | None = None
    created: date | None = None
    created_by: str | None = Field(default=None, max_length=120)
    created_at: datetime | None = None
    updated: date | None = None
    updated_by: str | None = Field(default=None, max_length=120)
    updated_at: datetime | None = None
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

    @field_validator("created_at", "updated_at")
    @classmethod
    def _timestamp_has_timezone(cls, value: datetime | None) -> datetime | None:
        if value is not None and value.tzinfo is None:
            raise ValueError("timestamp must include a timezone")
        return value


class RetrievalRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    domains: list[str] = Field(default_factory=list)
    limit: int = Field(default=10, ge=1, le=50)
    include_restricted: bool = False
    fallback: bool = True
    strict: bool = False


class RetrievalHit(BaseModel):
    id: str
    title: str
    domain: str
    record_type: str
    confidence: Confidence
    sensitivity: Sensitivity
    verification: str
    status: RecordStatus = "active"
    supersedes: str | None = None
    superseded_by: str | None = None
    sources: list[str] = Field(default_factory=list)
    related: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    updated: date | None = None
    created_by: str | None = None
    created_at: datetime | None = None
    updated_by: str | None = None
    updated_at: datetime | None = None
    path: str
    content: str
    snippet: str | None = None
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
    last_sync_at: str | None = None
    index_errors: int = 0
    proxy_enabled: bool = False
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


class MemoryProposal(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    domain: str
    record_type: str
    content: str = Field(min_length=1, max_length=20000)
    confidence: Confidence = "unverified"
    sensitivity: Sensitivity = "private"
    source: str = "agent"
    related: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)


class FeedbackRequest(BaseModel):
    text: str = Field(min_length=1, max_length=20000)
    source: str = "agent"
    sensitivity: Sensitivity = "private"


class MemoryCandidate(BaseModel):
    id: str
    title: str
    domain: str
    record_type: str
    content: str
    confidence: Confidence
    sensitivity: Sensitivity
    source: str | None = None
    proposed_by: str | None = None
    status: str
    conflict_with: str | None = None
    proposed_at: str
    reviewed_at: str | None = None
    reviewer_note: str | None = None
    related: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    duplicate: bool = False


class MemoryCandidatesResponse(BaseModel):
    count: int
    candidates: list[MemoryCandidate]


class MemoryHistoryEvent(BaseModel):
    id: int
    event_type: str
    record_id: str | None = None
    actor: str
    timestamp: str
    details: str


class MemoryHistoryResponse(BaseModel):
    count: int
    events: list[MemoryHistoryEvent]


class EvidenceResult(BaseModel):
    title: str
    url: str
    snippet: str = ""
    source_type: str = "unknown"
    reliability: str = "unknown"
    publisher: str | None = None
    published_at: str | None = None
    provider: str = "unknown"
    origin: str = "external"
    record_id: str | None = None


class EvidenceSearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    max_results: int = Field(default=5, ge=1, le=10)
    include_local: bool = True


class EvidenceSearchResponse(BaseModel):
    query: str
    count: int
    results: list[EvidenceResult]
    errors: list[str] = Field(default_factory=list)


class EvidenceFetchRequest(BaseModel):
    url: str = Field(min_length=1, max_length=2000)


class EvidenceFetchResponse(BaseModel):
    url: str
    title: str
    text: str
    publisher: str | None = None
    published_at: str | None = None
    source_type: str = "unknown"
    reliability: str = "unknown"
    content_type: str
    truncated: bool = False


class EvidenceReferenceRequest(BaseModel):
    url: str = Field(min_length=1, max_length=2000)
    title: str = Field(min_length=1, max_length=300)
    finding: str = Field(min_length=1, max_length=20000)
    claim: str = Field(default="", max_length=2000)
    interpretation: str = Field(default="", max_length=5000)
    published_at: str | None = None
    related: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    notes: str = Field(default="", max_length=5000)
    source_type: str | None = None
    reliability: str | None = None
    publisher: str | None = None


class EvidenceReferenceResponse(BaseModel):
    record_id: str
    path: str
    source_type: str
    reliability: str


class ProjectCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=5000)
    project_id: str | None = None
    subfolder: bool = False
    repo: str | None = None


class ProjectCreateResponse(BaseModel):
    record_id: str
    path: str
    subfolder: bool
    dashboard_link: str
    repo: str | None = None


class WorkLogRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    goal: str = Field(min_length=1, max_length=2000)
    actions: list[str] = Field(min_length=1, max_length=50)
    decisions: list[str] = Field(default_factory=list, max_length=50)
    evidence: list[str] = Field(default_factory=list, max_length=50)
    next_step: str | None = Field(default=None, max_length=2000)
    status: str | None = Field(default=None, max_length=2000)
    entry_date: date | None = None


class WorkLogResponse(BaseModel):
    record_id: str
    path: str
    entry_date: str
    title: str
    version: int
    dashboard_path: str | None = None


class ProjectSummary(BaseModel):
    id: str
    title: str
    path: str
    status: str
    latest_worklog: str | None = None
    latest_worklog_title: str | None = None
    repo: str | None = None
    issues: list[str] = Field(default_factory=list)


class ProjectAttentionResponse(BaseModel):
    current: ProjectSummary | None = None
    attention: list[ProjectSummary] = Field(default_factory=list)
    projects: int


class CaptureNoteRequest(BaseModel):
    path: str = Field(min_length=1, max_length=1000)
    domain: str | None = None
    record_type: str | None = None
    sensitivity: Sensitivity | None = None
    confidence: Confidence | None = None
    title: str | None = Field(default=None, max_length=500)
    record_id: str | None = None
    tags: list[str] = Field(default_factory=list)
    related: list[str] = Field(default_factory=list)
    dry_run: bool = False


class CaptureNoteResponse(BaseModel):
    source: str
    record_id: str
    path: str
    title: str
    domain: str
    record_type: str
    sensitivity: str
    status: str
    warnings: list[str] = Field(default_factory=list)
    error: str | None = None


class CaptureInboxRequest(BaseModel):
    domain: str | None = None
    record_type: str | None = None
    sensitivity: Sensitivity | None = None
    confidence: Confidence | None = None
    tags: list[str] = Field(default_factory=list)
    related: list[str] = Field(default_factory=list)
    min_age_seconds: int = Field(default=0, ge=0, le=86400)
    dry_run: bool = False


class CaptureBatchResponse(BaseModel):
    captured: list[CaptureNoteResponse]
    failed: list[CaptureNoteResponse]
    skipped: list[CaptureNoteResponse]


class CaptureStatusNote(BaseModel):
    path: str
    title: str
    modified: str
    suggested_domain: str
    suggested_record_type: str


class CaptureStatusResponse(BaseModel):
    inbox_count: int
    inbox: list[CaptureStatusNote]
    index_errors: list[dict[str, str]]
    last_sync_at: str | None = None
