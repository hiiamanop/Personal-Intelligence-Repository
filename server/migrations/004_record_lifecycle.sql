ALTER TABLE records ADD COLUMN status TEXT NOT NULL DEFAULT 'active';
ALTER TABLE records ADD COLUMN supersedes TEXT;
ALTER TABLE records ADD COLUMN superseded_by TEXT;
