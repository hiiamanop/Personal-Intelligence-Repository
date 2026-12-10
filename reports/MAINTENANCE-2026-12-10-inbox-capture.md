# Maintenance Note. Obsidian Inbox Capture

## Date

2026-12-10.

## Purpose

Close the gap between free-form Obsidian notes and PIR records. Before this change, only notes with complete frontmatter and a domain path were indexed. A plain note, an inbox note with partial frontmatter, and a daily note were all invisible to PIR.

## What changed

- Added `vault/Inbox/` as a staging area for free-form notes.
- Added `pir capture note`, `pir capture all`, and `pir capture status`.
- Added `capture_note`, `capture_inbox`, and `capture_status` MCP tools.
- Added `/capture/note`, `/capture/inbox`, and `/capture/status` HTTP routes.
- Added the generated inbox dashboard at `09-Dashboards/inbox.md`.
- Added last-sync statistics and errors to `index_meta`.
- Added `index_errors` and `last_sync_at` to the health endpoint.
- Added a periodic reconciliation loop, default 300 seconds.
- Added dynamic Obsidian templates and configured the native Templates and Daily Notes plugins.
- Added `Inbox/README.md` and the capture specification.

## Capture flow

A note in `vault/Inbox/` is captured with this flow.

1. Resolve the path and confirm it is inside `vault/Inbox/`.
2. Read the note and parse optional frontmatter.
3. Merge existing metadata with explicit overrides.
4. Generate the id, title, dates, source, and required fields.
5. Write the destination atomically under the domain folder.
6. Index the destination.
7. Remove the inbox source only after indexing succeeds.
8. Audit a `note_captured` event.
9. Refresh the inbox dashboard.

User-authored notes start as `confidence: unverified` and `verification: pending`. They are not agent proposals and do not require memory approval.

Defaults are `03-Knowledge`, `knowledge`, `private`. The owner can override domain, type, sensitivity, confidence, title, id, tags, and related records.

## Automatic capture

Capture runs automatically in two places.

- The PIR service captures stable inbox notes on startup when `auto_capture_inbox` is enabled. The default minimum age is 60 seconds.
- The OpenCode plugin captures stable inbox notes when it loads and when a new session is created.

The automatic path skips notes modified within the minimum age and today's daily note under `Inbox/Daily/`. Older daily notes are captured as `07-Memory` memory records. Failed notes stay in the inbox and appear in the dashboard.

The plugin reports auto-captured notes in the session bootstrap. Manual capture remains available for notes that are still being written or need explicit metadata.

## Inbox dashboard

`09-Dashboards/inbox.md` lists notes waiting for capture with their suggested destination. It also lists the last indexing errors and the capture commands. The dashboard is generated when the inbox has notes or when there are indexing errors. It is not edited by hand.

The OpenCode plugin includes the inbox count in the session bootstrap when notes are waiting. The model can mention it and suggest `pir capture all` or the `capture_inbox` tool.

## Index health

The indexer stores the latest synchronization result in `index_meta`.

- `last_sync_at`
- `last_sync_files_seen`
- `last_sync_indexed`
- `last_sync_unchanged`
- `last_sync_deleted`
- `last_sync_errors`

The health endpoint reports `index_errors` and `last_sync_at`. `pir capture status` and the inbox dashboard read the same data.

## Periodic reconciliation

The service runs `indexer.sync()` every `PIR_RECONCILE_INTERVAL_SECONDS`, default 300 seconds. The scan runs in a worker thread. If it finds changes or errors, it regenerates the inbox dashboard when the content changed. A value of zero or less disables the loop.

## Templates

Obsidian's native Templates plugin points to `Templates/`. The quick capture template creates a free-form note with a title and date. Structured templates use `{{title}}` and `{{date}}` and timestamp-based ids, so repeated inserts do not collide.

Obsidian's native Daily Notes plugin writes to `Inbox/Daily/` using the quick capture template. Daily notes are captured with the same command.

## Verification

- The test suite passed with 71 tests.
- The capture tests cover plain notes, existing frontmatter, overrides, dry run, path rejection, restricted permissions, partial batch failure, status, dashboard refresh, sync error storage, recent-note skipping, and current-day daily note skipping.
- Automatic capture is covered by the minimum-age and daily-note tests.
- The API tests cover capture authentication, status, and a capture round trip.
- The MCP test covers `capture_status` and `capture_note`.
- A temporary CLI vault captured a note to `03-Knowledge/knowledge-cli-capture.md` and preserved the body.
- `pir project audit` remains clean.
- The service restarted at version 0.12.0 with 22 records, the watcher running, MCP ready, and `index_errors` at zero.
- A temporary service with a stable note auto-captured it on startup and logged `auto-captured 1 inbox notes`. Today's daily note stayed in `Inbox/Daily/`.
- The OpenCode plugin auto-captured a stable note on session creation and logged `PIR auto-captured 1 notes`.
- A temporary inbox note made the OpenCode plugin log `PIR inbox 1 notes waiting for capture` before auto-capture was enabled.
- The temporary records, notes, and test sessions were removed after verification.

## Decisions

- Keep `Inbox/` outside the index. Capture is the explicit transition from a draft to a record.
- Default to a knowledge record. The owner can override classification.
- Treat user-authored notes as unverified and pending. Do not route them through memory approval.
- Write the destination before deleting the source. A failed index leaves the source in place.
- Generate the inbox dashboard only when there is content or an indexing error. An empty dashboard would add noise.
- Run reconciliation in a worker thread. The synchronous indexer must not block the event loop.
- Skip notes modified within the minimum age and today's daily note in automatic capture. Stable notes are captured, active notes are not.

## Boundaries

- No attachment, PDF, image, or canvas capture.
- No native Obsidian plugin.
- No automatic model classification.
- No remote capture.
- The inbox dashboard is derived data. Do not edit the table by hand.
- The periodic scan is a safety net, not a replacement for the watcher.
- Automatic capture is conservative. It does not capture a note that is still being written, and it does not move today's daily note.

## Next

Use `Inbox/` for free-form notes and capture them regularly. The next meaningful step is to observe which notes are actually written and whether the default classification needs adjustment. No new phase is defined.
