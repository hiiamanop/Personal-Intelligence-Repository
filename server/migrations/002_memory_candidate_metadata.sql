ALTER TABLE memory_candidates ADD COLUMN related_json TEXT NOT NULL DEFAULT '[]';
ALTER TABLE memory_candidates ADD COLUMN tags_json TEXT NOT NULL DEFAULT '[]';
