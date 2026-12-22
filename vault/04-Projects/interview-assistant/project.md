---
id: project-interview-assistant
title: Interview Assistant
domain: 04-Projects
record_type: project
confidence: confirmed
verification: verified-by-owner
created: '2026-12-22'
updated: '2026-12-22'
last_verified: '2026-12-22'
review_after: null
sensitivity: private
sources:
- cli:project-new
repo: /Users/ahmad/Projects/interview-assistant
related: []
tags:
- project
version: 8
---

# Interview Assistant

## Objective

Electron desktop interview co-pilot with Hex STT, OpenCode Go/CLI/9Router answer backends, auto-follow AI interviewer, and end-to-end guide.

## Status

active

## Architecture

- Electron main process owns provider transport, Hex CLI invocation, settings env persistence, and updater checks.
- React + TypeScript + Vite renderer owns HUD, settings, audio capture, VAD, and auto-follow orchestration.
- Speech-to-text uses `hex transcribe <wav> --language id|en --json` with the selected Hex model, falling back to local Xenova Whisper.
- Answer providers: OpenCode Go (`deepseek-v4.1-flash`, reasoning max), Claude Code CLI, Codex CLI, Gemini CLI, Antigravity CLI (`agy`), and 9Router OpenAI-compatible API (default combo `main`).
- Auto-follow captures system loopback or microphone, segments interviewer speech with VAD, transcribes with Hex, and auto-sends questions.
- Pull requests #2 and #3 are merged into `main` at `3e34df5` and `5341ad7`.

## Constraints

- macOS is the primary target, with PowerShell/PulseAudio paths for Windows/Linux.
- Hex must be installed with a ready transcription model.
- Claude/Codex/Gemini/Antigravity desktop apps do not expose headless scripting directly; their companion CLIs use the same account login.
- Screenshot analysis requires OpenCode Go or a vision-capable 9Router combo.
- Never commit `.env` or tokens.

## Decisions

- Use Hex CLI as primary STT and keep local Whisper as fallback.
- Borrow local OpenCode login when `OPENCODE_API_KEY` is blank.
- Keep OpenCode Go as default answer provider, with CLI agents and 9Router as alternatives.
- Default auto-follow source is system loopback, with microphone as a switchable fallback.
- Default 9Router config is `http://127.0.0.1:20128/v1` with combo `main`; omit OpenCode-specific `reasoning_effort` for 9Router.

## Lessons

- GUI desktop apps are not scriptable backends; the companion CLI is the stable headless surface.
- Testing connection for CLI providers only proves the binary exists, not that it is authenticated or that the selected model works.
- Parallel PIR work-log writes against one project record can race and corrupt the Markdown; append work logs sequentially.

## Next milestone

Keep provider documentation and tests aligned with provider changes. PR #4 tracks 9Router, Antigravity CLI, and first-run provider detection; review and merge it, then verify the first-run chooser in a packaged build.

## Work log

### 2026-12-22 — Add first-run provider detection and chooser

- Goal. Keep OpenCode Go as the default answer provider while detecting available providers on first launch and letting the user choose one.
- Actions.
  - Added electron/providers.ts to detect OpenCode API key or local login, Claude Code/Codex/Gemini/Antigravity CLI binaries, and 9Router reachability.
  - Added providers:detect IPC and preload API, plus first-run ProviderOnboardingModal with OpenCode Go selected by default.
  - Added provider detection badges and refresh button in Settings, and updated README, END_TO_END_GUIDE, and tests.
  - Committed as c432ca5 on feat/9router-antigravity-providers and pushed to PR #4.
- Decisions.
  - Keep OpenCode Go as default; first-run detection marks providers as detected or not found and saves the chosen provider plus providerSetupCompleted.
- Evidence.
  - 74 unit tests pass; tsc --noEmit and npm run build pass; PR #4 head c432ca5 is open and mergeable.
- Next. Review and merge PR #4, then verify first-run chooser in a packaged build.

### 2026-12-22 — Add Antigravity CLI and 9Router providers, open PR #4

- Goal. Let the app use Antigravity CLI and 9Router combo main as answer backends, and document Claude/Codex app users through companion CLIs.
- Actions.
  - Added Antigravity CLI provider using agy stream-json stdin/stdout with ANTIGRAVITY_BIN or AGY_BIN override and parsing for step_update/result events.
  - Added 9Router provider with configurable Base URL, API key, and combo/model defaulting to main, SSE streaming, and /models test connection.
  - Updated Settings, preload, main env persistence, README, END_TO_END_GUIDE, and tests.
  - Committed changes on feat/9router-antigravity-providers and opened PR #4.
- Evidence.
  - PR #4 is open and mergeable; 67 unit tests pass; tsc --noEmit and npm run build pass.

### 2026-12-22 — Add 9Router provider with combo main

- Goal. Allow the app to use a local or remote 9Router instance as an answer backend using combo main.
- Actions.
  - Added 9Router OpenAI-compatible provider with configurable Base URL, API key, and combo/model name defaulting to main.
  - Implemented SSE streaming, /models connection test, Settings fields, env variables `NINEROUTER_BASE_URL`, `NINEROUTER_API_KEY`, `NINEROUTER_MODEL`, and provider id `9router`.
  - Updated README and `docs/END_TO_END_GUIDE.md`, and added `electron/ninerouter.test.mjs`.
  - Verified 67 tests, `tsc`, and `vite build`.
- Decisions.
  - Default to `http://127.0.0.1:20128/v1` and combo `main`; omit OpenCode `reasoning_effort` from 9Router requests.

### 2026-12-22 — Add auto-follow AI interviewer, CLI agent providers, and end-to-end guide

- Goal. Let the app follow an AI interviewer automatically with selectable audio source and replace OpenCode with locally logged-in agent CLIs.
- Actions.
  - Added AutoInterviewerService with VAD segmentation, Hex transcription, automatic answers, and loopback or microphone source switched in Settings.
  - Added provider abstraction for Claude Code CLI, Codex CLI, Gemini CLI, and Antigravity CLI `agy` with headless streaming, cancellation, and binary overrides.
  - Added `docs/END_TO_END_GUIDE.md` covering fresh installation, permissions, settings, auto-follow, CLI providers, and troubleshooting; updated README and `.env.example`.
  - Verified 63 tests, `tsc`, and `vite build`; opened and merged PR #3.
- Decisions.
  - Use system loopback as the recommended auto-follow source and keep microphone as fallback because loopback was not available in the current environment.
- Evidence.
  - PR #3 merged at `5341ad7`; tests cover auto-follow segmenter and CLI agent argument/event parsing.

### 2026-12-21 — Revert to native typer baseline, then switch STT to Hex and answers to OpenCode Go

- Goal. Restore the app to the Add cross-platform native keystroke typer commit while preserving newer work, then configure Hex STT and OpenCode Go DeepSeek answers.
- Actions.
  - Created backup branch `backup/sebelum-revert-2026-12-21` at `2dc9596` and restored `main` to `dbed2e4`.
  - Added Hex CLI transcription using the selected Hex model (Qwen3-ASR 1.7B) with local Whisper fallback and busy retry.
  - Replaced OpenRouter answers with OpenCode Go `deepseek-v4.1-flash` at `reasoning_effort: max`, using `OPENCODE_API_KEY` or local `opencode auth export`.
  - Updated settings, `.env.example`, storage migration, README, and unit tests; opened and merged PR #2.
  - Verified 38 tests, `tsc`, `vite build`, live Hex transcription, and live OpenCode Go SSE chat.
- Decisions.
  - Keep OpenCode API key blank by default so the app reuses the local OpenCode login.
- Evidence.
  - PR #2 merged at `3e34df5`; Hex transcribe returned transcript from generated WAV; OpenCode Go usage returned HTTP 200 and stream returned OK.
