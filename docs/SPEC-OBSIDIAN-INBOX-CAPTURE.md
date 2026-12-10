# Spec. Obsidian Inbox Capture

## Status

Approved for implementation on 2026-12-10.

## Problem

PIR only indexes Markdown files that already have complete PIR frontmatter and live under a domain folder. Obsidian produces free-form notes. A note written in Obsidian therefore disappears from PIR's view unless the owner manually creates a valid record.

A test with four note shapes confirmed the gap. A plain note without frontmatter, an inbox note with incomplete frontmatter, and a daily note with incomplete frontmatter were all rejected. Only the fully structured record under `03-Knowledge` was indexed.

The failure is also invisible. The service calls `indexer.sync()` at startup but discards the returned errors. The health endpoint does not report indexing errors. The owner has no way to see which notes were skipped.

## Goals

- Capture free-form Obsidian notes from `vault/Inbox/` into valid PIR records.
- Preserve the note body exactly.
- Generate the required frontmatter and a stable record id.
- Move the captured note into the correct domain folder.
- Let the owner override domain, record type, title, id, sensitivity, tags, and related records.
- Show inbox notes and indexing problems in a generated dashboard.
- Store the last indexing errors and expose them through health and CLI.
- Reconcile the vault periodically so missed watcher events do not leave notes unindexed.
- Make Obsidian templates usable with dynamic title and date values.
- Keep Obsidian as a client. No Obsidian runtime dependency and no native Obsidian plugin in this slice.

## Non-goals

- No attachment, PDF, image, or canvas indexing.
- No automatic LLM classification of inbox notes.
- No automatic approval of agent-proposed memory.
- No remote access.
- No native Obsidian plugin.
- No semantic retrieval or embedding model.

## User flows

### Capture one note

1. The owner writes a free-form note under `vault/Inbox/`.
2. The owner runs `pir capture note "Inbox/my-note.md"` or asks the agent to call `capture_note`.
3. PIR reads the note, derives metadata, writes the record, indexes it, and removes the inbox source.
4. The note appears in retrieval and in the appropriate domain folder.
5. The owner can review or edit the record in Obsidian.

### Capture the inbox

1. The owner runs `pir capture all`.
2. PIR captures every Markdown file under `vault/Inbox/` in sorted order.
3. Notes that fail are left in place with a clear error.
4. The command prints a summary of captured, skipped, and failed notes.
5. The inbox dashboard reflects the new state.

### Review inbox status

1. The owner runs `pir capture status`.
2. PIR regenerates `vault/09-Dashboards/inbox.md` and prints the status as JSON.
3. The dashboard lists notes waiting for capture, the suggested destination, and the last indexing errors.
4. The OpenCode plugin includes the inbox count in the session bootstrap when notes are waiting.

### Dry run

1. The owner runs `pir capture note <path> --dry-run` or `pir capture all --dry-run`.
2. PIR returns the planned record id, path, domain, and record type.
3. No file is written, moved, deleted, or indexed.

## Inbox rules

- The inbox is `vault/Inbox/`.
- Notes may live in subfolders, including `Inbox/Daily/`.
- Only `.md` files are captured.
- Hidden files and directories are ignored.
- Files with the `.tmp` suffix are ignored.
- The inbox is not indexed until a note is captured.
- A captured note is moved to `vault/<domain>/<record-id>.md`.
- Restricted notes move to `vault/07-Memory/restricted/<record-id>.md`.
- The original file is removed only after the new record is indexed successfully.
- If indexing fails, the new file is removed and the inbox source stays in place.

## Capture metadata

Defaults

- `domain` is `03-Knowledge`.
- `record_type` is `knowledge`.
- `confidence` is `unverified`.
- `verification` is `pending`.
- `sensitivity` is `private`.
- `created`, `updated`, and `last_verified` use today.
- `review_after` is null.
- `version` is 1.
- `sources` includes `obsidian:<inbox-relative-path>`.

Inference

- Existing frontmatter wins when its values are valid.
- Title uses the existing `title`, then the first H1, then the filename stem.
- Id uses the existing `id` when valid and unique, otherwise a prefix and a slug of the title.
- Prefix follows the record type, for example `knowledge-`, `feedback-`, `preference-`, `project-`, `memory-`, or `note-`.
- Unknown frontmatter properties are preserved.
- Existing tags and related records are preserved.
- Existing dates are preserved when valid.
- `updated` and `last_verified` always move to today.
- `sources` merges existing sources with the inbox source.
- `repo` and other non-model properties are preserved.

Overrides

The CLI and MCP tool accept `domain`, `record_type`, `sensitivity`, `confidence`, `title`, `record_id`, `tags`, and `related`.

## Obsidian templates

The templates under `vault/Templates/` must work with the native Obsidian Templates plugin.

- `Templates/quick-capture.md` creates a free-form inbox note with a title and date. It leaves the frontmatter to the capture command.
- Structured templates use `{{title}}` and `{{date:YYYY-MM-DD}}`.
- Generated ids use a timestamp, for example `knowledge-{{date:YYYYMMDDHHmmss}}`, so repeated inserts do not collide.
- `.obsidian/templates.json` points the Templates plugin to `Templates`.
- `.obsidian/daily-notes.json` writes daily notes to `Inbox/Daily` using the quick capture template.
- The owner can change these settings in Obsidian. PIR does not require the native templates to work.

## Index health

The indexer stores the latest synchronization result in `index_meta`.

- `last_sync_at`
- `last_sync_files_seen`
- `last_sync_indexed`
- `last_sync_unchanged`
- `last_sync_deleted`
- `last_sync_errors` as a JSON list of `{path, error}` items.

The health endpoint adds `index_errors` and `last_sync_at`.

`pir doctor` reports indexing errors when present.

## Periodic reconciliation

- The service runs a full `indexer.sync()` every 300 seconds by default.
- The interval is configurable through `PIR_RECONCILE_INTERVAL_SECONDS`.
- A value of zero or less disables the periodic scan.
- The scan runs in a worker thread so it does not block the event loop.
- After a scan with changes or errors, the service regenerates the inbox dashboard if its content changed.
- The project register is not regenerated on every scan. It remains event-driven and manually refreshable.

## Automatic capture

Capture runs automatically in two places.

- The PIR service captures stable inbox notes on startup when `auto_capture_inbox` is enabled. The environment variables are `PIR_AUTO_CAPTURE_INBOX` and `PIR_AUTO_CAPTURE_MIN_AGE_SECONDS`.
- The OpenCode plugin captures stable inbox notes when it loads and when a new session is created. The plugin options are `autoCaptureInbox` and `autoCaptureMinAgeSeconds`.

The automatic path uses these safeguards.

- A note modified within the last 60 seconds is skipped. The default is configurable.
- Today's daily note under `Inbox/Daily/` is skipped because it is still active. Older daily notes are captured.
- Daily notes default to `07-Memory` and `memory` instead of `03-Knowledge`.
- Failed notes stay in the inbox and appear in the dashboard.
- The plugin reports what it auto-captured in the session bootstrap.

Manual capture remains available for notes that are still being written or need explicit metadata.

## Inbox dashboard

Path is `vault/09-Dashboards/inbox.md`.

The dashboard contains

- Notes waiting for capture with file, title, modified time, and suggested destination.
- Indexing errors with file and reason.
- The last synchronization time and counts.
- Capture command examples.

The dashboard is generated on service startup when the inbox has notes or there are indexing errors. It is also generated after a capture, after a status request, and after a periodic scan that changes its content. It is not edited by hand.

## CLI

```sh
uv run pir capture note "Inbox/my-note.md"
uv run pir capture note "Inbox/my-note.md" --domain 03-Knowledge --type knowledge
uv run pir capture note "Inbox/my-note.md" --sensitivity private --tag idea
uv run pir capture note "Inbox/my-note.md" --dry-run
uv run pir capture all
uv run pir capture all --dry-run
uv run pir capture status
```

The commands print JSON. Errors go to stderr and return a non-zero exit code.

## API

- `POST /capture/note`
- `POST /capture/inbox`
- `GET /capture/status`

All routes require the local bearer token. The `/capture` prefix is added to the protected prefixes.

## MCP

Write tools

- `capture_note` captures one inbox note with optional overrides.
- `capture_inbox` captures every inbox note with optional dry run.

Read tools

- `capture_status` returns the inbox notes and indexing errors without writing the dashboard.

The PIR session bootstrap includes the inbox count when notes are waiting.

## Security

- Capture accepts only paths inside `vault/Inbox/`.
- Paths are resolved and checked with `is_relative_to` before reading or writing.
- Destination paths must be inside `vault/<domain>/` or `vault/07-Memory/restricted/`.
- Secret sensitivity is rejected.
- Restricted records require the `07-Memory` domain and the restricted folder.
- The restricted directory is created with owner-only permissions. Restricted files are written with owner-only permissions.
- Capture actions write an audit event with the source path, record id, domain, and record type.
- The note body is never sent to an external model. Capture is a local file operation.

## Acceptance criteria

- A plain Markdown note in `Inbox/` can be captured and becomes a valid record.
- The captured body matches the original body.
- The inbox source is removed only after successful indexing.
- A failed capture leaves the source in place and reports the reason.
- The CLI, API, and MCP tool share the same capture behavior.
- `pir capture all` processes multiple notes and reports partial failures.
- Dry run makes no filesystem changes.
- The inbox dashboard lists waiting notes and indexing errors.
- The health endpoint reports the indexing error count and last sync time.
- The service reconciles the vault on the configured interval.
- Obsidian templates use dynamic title and date values and do not collide on repeated inserts.
- All existing tests pass and new tests cover capture, status, dashboard, index error storage, and periodic reconciliation helpers.
- Documentation and the maintenance report are updated.
- The service restarts cleanly and the plugin reports the new version.

## Risks and mitigations

- Risk. A note with malformed frontmatter cannot be parsed.
  - Mitigation. Capture treats the frontmatter as optional. A malformed block is preserved as body text and the note is captured with generated metadata. The result reports that the frontmatter was not parsed.
- Risk. Two notes produce the same id.
  - Mitigation. Existing ids are validated. Generated ids use the record type prefix and slug. On collision, a short hash suffix is added. Explicit duplicate ids fail with a clear error.
- Risk. A capture moves a file the owner is editing.
  - Mitigation. Capture reads the file once, writes the destination atomically, indexes it, then removes the source. The command reports the move. The owner can undo it with Git.
- Risk. Periodic sync and the watcher write at the same time.
  - Mitigation. SQLite runs in WAL mode. Each indexer call opens its own connection. The sync is idempotent.
- Risk. The inbox dashboard creates a watcher feedback loop.
  - Mitigation. The dashboard writer compares content before writing and skips unchanged output.
- Risk. Classification defaults are wrong.
  - Mitigation. The default is intentionally generic. The owner can override domain, type, title, tags, and sensitivity. The record starts unverified and pending.

## Out of scope

- Attachments and PDFs.
- Canvas files.
- Native Obsidian plugin.
- Automatic classification with a model.
- Memory approval for user-authored notes.
- Remote capture.
