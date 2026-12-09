---
id: project-ii5022-uas-survey-paper
title: II5022 UAS Survey Paper
domain: 04-Projects
record_type: project
confidence: confirmed
verification: verified-by-owner
created: '2026-12-09'
updated: '2026-12-09'
last_verified: '2026-12-09'
review_after: null
sensitivity: private
sources:
- cli:project-new
repo: null
related: []
tags:
- project
version: 1
---

# II5022 UAS Survey Paper

## Objective

Course final project for II5022 Advanced Intelligent Systems at ITB. A survey paper on claim-level attribution in retrieval-augmented generation for scientific writing, derived from the Telaah evidence-grounded research assistant. Workspace: ~/Projects/ii5022-uas-survey (paper in paper/, slide in slides/).

## Status

Paper and slide are complete. The current deliverables are a 4-page IEEE two-column paper, a one-slide presentation, verified references, and submission copies in `upload/`. The remaining administrative step is row 3 of the course spreadsheet and any required similarity check.

## Architecture

The survey is derived from Telaah. Source papers are collected with Telaah's OpenAlex grabber and stored under `data/survey/papers/`. Reference metadata is resolved through OpenAlex and Crossref. Quotations are checked with `telaah.evidence.verify_quote`. The paper and slide compile with Tectonic from `paper/main.tex` and `slides/slide.tex`.

## Constraints

- IEEE two-column format.
- Minimum 4 pages including references.
- Section VIII must describe AI assistance.
- Every reference must be verifiable.

## Decisions

- Use verifiable attribution in retrieval-augmented scientific generation as the survey lens.
- Anchor on the Q1 ACM Computing Surveys survey and use OpenScholar as the strongest empirical reference.
- Keep the paper at 4 pages and the slide at one 16:9 slide.
- Do not submit the intermediate drafts in `paper/main-v2.pdf`, `paper/main-v3.pdf`, or `paper/archive/`.

## Lessons

- Quote verification proves presence, not support. The interpretation still needs judgment.
- Structural and formatting checks matter because the assignment has a hard page minimum.

## Next milestone

Fill row 3 of the course spreadsheet with the topic, primary reference, journal, Q1, and DOI link. Run the similarity check if the course still requires it.

## Work log

### 2026-12-09 — Record reconciliation

- Goal. Bring the PIR project record in line with the actual workspace.
- Actions.
  - Read the repository README and recorded the current deliverables, references, and build commands.
  - Replaced the template sections with the actual paper status and constraints.
- Evidence.
  - `README.md` documents the 4-page paper, the slide, the verified references, and the submission copies.
- Next. Fill row 3 of the course spreadsheet and run the similarity check if required.
