# Inbox

Drop free-form notes here. PIR does not index this folder until a note is captured.

## Capture one note

```sh
uv run pir capture note "Inbox/my-note.md"
```

## Capture everything

```sh
uv run pir capture all
```

Capture writes the required frontmatter, moves the note into its domain folder, indexes it, and removes the inbox source. The body is preserved.

## Check status

```sh
uv run pir capture status
```

Open `09-Dashboards/inbox.md` for the generated view.

## Daily notes

Obsidian writes daily notes to `Inbox/Daily/`. Capture them with the same command.
