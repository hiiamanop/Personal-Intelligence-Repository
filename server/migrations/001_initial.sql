CREATE TABLE IF NOT EXISTS records (
    id TEXT PRIMARY KEY,
    path TEXT UNIQUE NOT NULL,
    title TEXT NOT NULL,
    domain TEXT NOT NULL,
    record_type TEXT NOT NULL,
    confidence TEXT NOT NULL,
    verification TEXT NOT NULL,
    sensitivity TEXT NOT NULL,
    created TEXT,
    updated TEXT,
    last_verified TEXT,
    review_after TEXT,
    version INTEGER NOT NULL DEFAULT 1,
    content_hash TEXT NOT NULL,
    mtime_ns INTEGER NOT NULL,
    size INTEGER NOT NULL,
    body TEXT NOT NULL,
    sources_json TEXT NOT NULL DEFAULT '[]',
    related_json TEXT NOT NULL DEFAULT '[]',
    indexed_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_records_domain ON records(domain);
CREATE INDEX IF NOT EXISTS idx_records_record_type ON records(record_type);
CREATE INDEX IF NOT EXISTS idx_records_confidence ON records(confidence);
CREATE INDEX IF NOT EXISTS idx_records_sensitivity ON records(sensitivity);
CREATE INDEX IF NOT EXISTS idx_records_updated ON records(updated);

CREATE TABLE IF NOT EXISTS record_tags (
    record_id TEXT NOT NULL REFERENCES records(id) ON DELETE CASCADE,
    tag TEXT NOT NULL,
    PRIMARY KEY (record_id, tag)
);

CREATE INDEX IF NOT EXISTS idx_record_tags_tag ON record_tags(tag);

CREATE TABLE IF NOT EXISTS record_links (
    from_id TEXT NOT NULL REFERENCES records(id) ON DELETE CASCADE,
    to_id TEXT NOT NULL,
    relation TEXT NOT NULL,
    PRIMARY KEY (from_id, to_id, relation)
);

CREATE INDEX IF NOT EXISTS idx_record_links_to ON record_links(to_id);

CREATE TABLE IF NOT EXISTS evidence (
    id TEXT PRIMARY KEY,
    record_id TEXT,
    title TEXT NOT NULL,
    url TEXT,
    publisher TEXT,
    published_at TEXT,
    retrieved_at TEXT NOT NULL,
    excerpt TEXT,
    source_type TEXT,
    reliability TEXT,
    verification TEXT,
    content_hash TEXT
);

CREATE TABLE IF NOT EXISTS memory_candidates (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    domain TEXT NOT NULL,
    record_type TEXT NOT NULL,
    content TEXT NOT NULL,
    confidence TEXT NOT NULL,
    sensitivity TEXT NOT NULL,
    source TEXT,
    status TEXT NOT NULL,
    conflict_with TEXT,
    proposed_at TEXT NOT NULL,
    reviewed_at TEXT,
    reviewer_note TEXT
);

CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_type TEXT NOT NULL,
    record_id TEXT,
    actor TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    details TEXT
);

CREATE TABLE IF NOT EXISTS index_meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE VIRTUAL TABLE IF NOT EXISTS records_fts USING fts5(
    record_id UNINDEXED,
    title,
    body,
    tags
);
