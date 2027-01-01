# Obsidian Integration

## Role of Obsidian

Obsidian is the primary human interface for reading, editing, and navigating the vault. It is not a runtime dependency. The PIR backend must continue to operate when Obsidian is closed.

## Vault layout

The initial layout follows the PIR domains. Folders are created when they have real content. Do not create empty folders just to complete the taxonomy.

```text
vault/
├── Inbox/
│   └── Daily/
├── 00-Identity/
├── 01-Cognition/
├── 02-Communication/
├── 03-Knowledge/
├── 04-Projects/
├── 05-Preferences/
├── 06-Feedback/
├── 07-Memory/
│   └── restricted/
├── 08-Evidence/
├── 09-Dashboards/
├── 10-Intellectual-Standards/
└── Templates/
```

The `Templates/` folder contains the standard record templates. Obsidian's native Templates plugin points to it through `.obsidian/templates.json`. The native Daily Notes plugin writes to `Inbox/Daily/` through `.obsidian/daily-notes.json`.

## Inbox capture

Obsidian produces free-form Markdown. PIR records require valid frontmatter and a domain path. The inbox is the bridge between the two.

1. Write a note in `Inbox/`.
2. Run `pir capture note "Inbox/my-note.md"` or `pir capture all`.
3. PIR writes the frontmatter, moves the note to the correct domain folder, indexes it, and removes the inbox source.
4. The body is preserved.
5. Failed notes stay in the inbox with a clear reason.

`Inbox/` is skipped by the indexer until capture. The generated dashboard at `09-Dashboards/inbox.md` lists waiting notes and indexing errors.

Capture also runs automatically when PIR starts and when a new OpenCode session is created. The automatic path skips notes modified within the last 60 seconds and skips today's daily note. Older daily notes are captured as `07-Memory` memory records.

User-authored notes start as `unverified` and `pending`. They are not agent proposals and do not require memory approval. The owner can review or edit them later.

## Markdown and frontmatter

Every knowledge record is a Markdown file with YAML frontmatter. The schema is defined in `docs/DATA_MODEL.md`.

The system must preserve frontmatter, wikilinks, tags, callouts, and ordinary Markdown. It must not rewrite the body unless the user asks for a change.

## Synchronization

The backend watches the vault with a file system watcher.

- Detect create, modify, delete, and rename events.
- Ignore `.obsidian/`, `.trash/`, temporary files, and editor swap files.
- Compute a content hash for every change.
- Skip unchanged files.
- Write index updates in a transaction.
- Record the file hash, size, and modification time.
- Reconcile the full vault on startup and periodically.

## Atomic writes

When PIR writes to the vault, it must write to a temporary file in the same directory, fsync, and rename the temporary file over the target. This prevents partial writes.

Before overwriting an existing file, compare the current hash with the hash the system last indexed. If the file changed since then, stop and report a conflict. Never overwrite a manual edit silently.

## Conflict handling

A conflict exists when the file on disk differs from the version the system intended to update, or when two processes modify the same file.

The system must preserve both versions, show the difference, and ask for a resolution. The conflict and resolution are recorded in the audit log.

## Rename and delete

- A rename is detected by the stable record id, not only by the path.
- A deleted file removes the record from the active index but keeps the audit event and Git history.
- A deleted file that is still referenced by other records produces a warning.

## Obsidian plugins

Prefer native Obsidian features.

- Properties and native search are sufficient for basic metadata and navigation.
- Templates or Templater are useful for consistent records.
- Dataview or Bases can power dashboards when native views are insufficient.
- The Local REST API plugin is optional. Use it only if direct file watching cannot meet a real requirement.
- Do not install multiple competing Obsidian MCP integrations. The PIR backend remains the authoritative retrieval service.

## Dashboards

`09-Dashboards/` contains human-facing overview notes. Initial dashboards should show active projects, recent changes, pending memory reviews, and knowledge gaps that the owner wants to track. Dashboards are views, not the source of truth.

## Backend independence

The backend reads and writes files directly. It does not import Obsidian code or require the Obsidian application to be running. Obsidian is a client of the vault, just like the backend.

## Performance

For a personal vault, a full reconciliation scan should be cheap. If the vault grows, the watcher handles incremental changes and the reconciliation scan runs less often.

## Backup

The vault is tracked in Git. The database is backed up separately or rebuilt from the vault. Before a migration or bulk edit, create a backup and verify that the index can be rebuilt.
