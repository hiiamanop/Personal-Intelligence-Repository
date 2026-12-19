---
id: project-markisha
title: Markisha
domain: 04-Projects
record_type: project
confidence: confirmed
verification: verified-by-owner
created: '2026-12-09'
updated: '2026-12-14'
last_verified: '2026-12-14'
review_after: null
sensitivity: private
sources:
- cli:project-new
repo: /Users/ahmad/Projects/markisha
related: []
tags:
- project
version: 11
---

# Markisha

## Objective

Smart parking for ITB Ganesha faculty lots. Camera-based slot detection, public availability web and screens, Telegram notifications for officers, and an admin dashboard for UPT K3L.

## Status

running

## Architecture

- pnpm monorepo with generated contracts shared by every service.
- `packages/contracts` is the source of truth, with OpenAPI, JSON Schema, examples, and generated TypeScript and Pydantic models.
- `apps/api` is a Fastify service for health, public lots, display and SSE, ingest, officer actions, and admin auth and configuration.
- `apps/web` is a Next.js App Router app for the public page, kiosk display, and admin dashboard.
- `services/detector` is a Python detector managed with uv. It currently exposes a stub CLI.
- Optional local Postgres runs through `infra/docker-compose.yml`.
- CI validates the contract on pull requests.

## Constraints

- Node.js 26 and the pinned pnpm version.
- Python 3.14 for the detector.
- Contract lint, validation, generation, and check must pass.
- Jira boards hide `Done` items by default, so the delivery log is the durable archive.

## Decisions

- Use a contract-first monorepo so the API, web app, and detector share one payload source.
- Use a Telegram bot for officer notifications.
- Record every reviewed pull request in `docs/delivery-log.md` and label the Jira ticket with `artifact`.

## Lessons

- A Jira board is a work-in-progress view, not an archive. Keep a delivery log for completed work.
- Contract changes require the full bundle, validate, generate, and check sequence.

## Next milestone

Not defined in the PIR record. The repository delivery log is the source of current work, and the remaining PRD scope continues there.

## Work log

### 2026-12-14 — Deploy and verify Markisha on webos

- Goal. Prepare the existing Markisha deployment on the webos server and verify the full stack is usable.
- Actions.
  - Confirmed Tailscale host webos at 100.89.13.81 and SSH access as ahmad using the markisha_deploy key.
  - Inspected ~/workspace/markisha on main at 61b02e5 with deploy/.env, Postgres volume, ONNX model, demo clips, and Cloudflare tunnel config present.
  - Started the existing db, api, and web containers without rebuilding, then confirmed detector and tunnel were already running.
  - Verified API health at http://markisha-api:3001/api/v1/health and public lots at /api/v1/public/lots.
  - Verified https://markisha.hiiamanop.my.id, admin redirect to login, display screens, and admin login with the seeded k3l user.
  - Confirmed Postgres contains 4 lots, 18027 slot observations, 32 incidents, and 3 events.
- Decisions.
  - Reused the existing images, deploy/.env, and persisted Postgres volume instead of rebuilding or reseeding slots.
  - Did not add a systemd autostart unit because it was outside the requested scope and the manual API container would need a compose cleanup first.
- Evidence.
  - https://markisha.hiiamanop.my.id returns HTTP 200 and renders Kantong Aula Barat, Kantong Aula Timur, Labtek V, and Labtek VIII.
  - GET /api/v1/health returns 200 with api_version 0.2.0.
  - GET /api/v1/public/lots returns live occupancy with is_stale false.
  - Admin login returns 200 with a JWT for role upt_k3l.
  - markisha-db is healthy, markisha-detector is running and writing violations, markisha-tunnel is serving the public hostname.
- Next. Optionally add a systemd user unit for Markisha autostart after reconciling the manually started markisha-api container with the compose-managed pod.

### 2026-12-14 — Open all four public live cameras

- Goal. Show a live camera on every calibrated demo lot instead of only Aula Barat.
- Actions.
  - Verified the saved slot polygons for all camera blocks and confirmed the dashboard edits are in Postgres.
  - Added aula-timur, labtek-5, and labtek-8 to CALIBRATED_DEMO_LOTS so all four public cards render their camera (PR #24, d942ceb).
  - Replaced the hardcoded Aula Barat caption with the current lot name.
  - Updated the demo documentation to describe the four live cards and the remaining polygon quality caveat.
  - Rebuilt the web image, recreated the container, and verified four live buttons, zero calibration notes, and four streams returning 200 with image bytes.
  - Recorded the change in docs/delivery-log.md (PR #25).
- Decisions.
  - Each lot still shows one camera; Labtek VIII uses cam-labtek-8-b1 while the new top-view cam-labtek-8-b2 remains dashboard-only.
  - Aula Timur, Labtek V, and Labtek VIII keep their hand-drawn polygons, which are still approximate.
- Evidence.
  - Six web tests passed and the production build completed.
  - Public page HTML contains four 'Lihat kamera live' buttons and no calibration notes.
  - Each of the four public MJPEG routes returned 200 with image data.
  - Screenshot of the landing page shows all four cameras open with per-lot captions.
- Next. Refine the Aula Timur polygons; consider mapping the Labtek VIII card to the top-view block 2 camera if that feed is preferred.

### 2026-12-13 — Persist calibrated slot polygons across restarts

- Goal. Make dashboard polygon edits survive API and detector restarts instead of being overwritten at detector startup.
- Actions.
  - Found the cause: markisha-detector run pushed every committed demo slot file with PUT /admin/blocks/{id}/slots on each start, replacing the Postgres rows saved by the Kalibrasi editor.
  - Removed slot pushing from run and added an explicit push-slots command for one-time seeding (PR #22, a331e39).
  - Added a detector test that seeds every configured camera from its committed file and updated the deployment and demo docs.
  - Rebuilt the detector image, recreated the container, and verified the startup log no longer reports pushed slots.
  - Edited labtek-8-b2 D01 through the API, restarted both API and detector, confirmed the edit survived, then restored the original polygon.
  - Recorded the fix in docs/delivery-log.md (PR #23).
- Decisions.
  - Slot seeding is now explicit. run only reads saved polygons, so dashboard edits win.
  - push-slots replaces saved polygons and is documented as a fresh-database step only.
- Evidence.
  - PR #22 CI passed with 18 detector tests.
  - Detector restart log shows only the stream line, no pushed slot lines.
  - Slot D01 shifted by 7 px through the admin API remained shifted after podman restart of markisha-api and markisha-detector, then was restored.
  - Public page still returns 200 and the detector still lists five cameras.
- Next. Redraw the labtek-8-b2 bays in the Kalibrasi editor. The edits now persist across restarts.

### 2026-12-13 — Deploy the UI revamp and a new Labtek VIII block 2 camera

- Goal. Keep the demo deployment current with the team UI revamp and add the new top-view clip as another live parking camera without claiming uncalibrated bays.
- Actions.
  - Inspected Atthar's revamp diff and confirmed the per-card live camera logic survives it.
  - Merged PR #19 (UI revamp, 2c981aa) and added cam-labtek-8-b2 for block labtek-8-b2 from the downloaded top-view clip (PR #20, a3b5fab).
  - Prepared a 1280x720 34 s sample and auto-calibrated 26 draft slot polygons from parked cars.
  - Restarted the stopped stack after the host reboot, rebuilt the web and detector images, and recreated both containers with podman-compose.
  - Recorded the deployment in docs/delivery-log.md (PR #21, b6d3ca0) and synced the server repository.
- Decisions.
  - The new camera is dashboard-only. The public live allowlist stays at four lots until its painted bays are drawn.
  - The 26-slot file is a draft from car boxes, explicitly not painted-bay calibration.
- Evidence.
  - Public page returns 200 with exactly one 'Lihat kamera live' button and three calibration-pending notes.
  - Detector lists five cameras and logs 26 demo slots pushed for cam-labtek-8-b2.
  - API reports labtek-8 with 59 total slots (33 from block 1 plus 26 from block 2).
  - Dashboard camera page renders five streams, and the Kalibrasi page for labtek-8-b2 loads the new frame with 26 editable slots.
- Next. Redraw the labtek-8-b2 bays on /admin/kalibrasi/labtek-8-b2 before exposing that lot publicly. Restore overlap 0.5 and violation 3 minutes after the demo.

### 2026-12-11 — Correction: only Aula Barat is bay-calibrated

- Goal. Correct the false all-area bay claim and leave one honest, working live camera for the presentation.
- Actions.
  - Restored the app after the server reboot by starting the database, API, web, detector, and tunnel.
  - Removed the misleading expanded car-box overlays from Aula Timur, Labtek V, and Labtek VIII.
  - Limited the public live camera to Aula Barat only; the other cards show a calibration-pending note and no camera.
  - Tightened Aula Barat to 12 painted bays: 10 top-row bays, the white car's bay, and the empty bay beside it.
  - Re-rendered the public demo video and verified the page shows 11 free of 12 with one live camera button.
- Decisions.
  - Do not present auto-calibrated car boxes as painted-bay calibration.
  - Keep one honest live camera on Aula Barat; the other areas need real bay drawing before they get a live overlay.
  - Exclude the partially cut red car and truck at the frame edges from the calibrated Aula Barat bays.
- Evidence.
  - Aula Barat now shows 11 free of 12, 8 percent occupied, with 10 top-row bays and the white car's bay red.
  - Exactly one Lihat kamera live button remains; the other three cards show the calibration-pending note.
  - Public page, demo page, and API health return 200 after the restart.
  - The screenshot confirms the one-live-camera state and the 12-bay Aula Barat count.
- Next. Present the Aula Barat demo. Afterward draw real bays for Aula Timur, Labtek V, and Labtek VIII on the Kalibrasi page, restore thresholds, and rotate the Telegram token.

### 2026-12-11 — All-area bay calibration and demo stack restart

- Goal. Restore the app after the server reboot and prepare all four lot cards for the morning presentation.
- Actions.
  - Started markisha-db, markisha-api, markisha-web, markisha-detector, and markisha-tunnel after the reboot.
  - Verified the database healthy, API health 200, web 200, and the Cloudflare tunnel connected.
  - Expanded the auto-calibrated slots for Aula Timur, Labtek V, and Labtek VIII into bay-style polygons through PUT /admin/blocks/{id}/slots.
  - Kept the 16 painted Aula Barat bays and the demo thresholds 0.3 overlap and 1 minute violation.
- Decisions.
  - Use API slot replacement for the other three lots so every card gets bay-style overlays without a detector image rebuild during the presentation.
  - Keep Aula Barat as the precise painted-bay example; the other lots are full and use expanded auto-calibration polygons.
- Evidence.
  - Public page returns 200 and API health returns ok.
  - Counts: Aula Barat 16 slots 14 free, Aula Timur 11 slots 0 free, Labtek V 38 slots 3 free, Labtek VIII 33 slots 2 free.
  - Detector restarted and pushed the 16 Aula Barat slots; tunnel reconnected after the reboot.
- Next. Present the demo. Afterward restore slot_overlap_threshold 0.5 and violation_minutes 3, and write the expanded slots into the detector image so a restart keeps them.

### 2026-12-11 — Demo calibration, per-card live cameras, and Telegram alerts

- Goal. Prepare Markisha for the demo with a correct Aula Barat calibration, per-card live cameras, and working Telegram alerts.
- Actions.
  - Merged PR #13 (committed detector assets), PR #14 (public demo, admin shell, Telegram proxy), PR #15 (Telegram reliability and live demo mode), PR #16 (painted bays and tiled detection), and PR #17 (per-card live cameras).
  - Replaced the four Aula Barat car boxes with 16 painted-bay polygons from the visible parking lines.
  - Added 2x2 tiled detection for the Aula Barat camera and a yellow uncertain-slot overlay.
  - Rendered the public demo from the Aula Barat clip with slot_overlap_threshold 0.3 and 14 confident free bays.
  - Added a Lihat kamera live / Tutup kamera live button to each public lot card and removed the global demo mode.
  - Configured the UPT K3L Telegram group and routed only outside-marking reports there.
  - Set the demo thresholds to slot_overlap_threshold 0.3 and violation_minutes 1.
- Decisions.
  - Use painted bays for Aula Barat instead of parked-car boxes; keep the auto-calibration shortcut for the other demo cameras.
  - Exclude the partially cut red car at the bottom edge and the green truck at the right edge from the calibrated Aula Barat bays.
  - Use per-card live camera controls; the default public page stays camera-free and the stream route only accepts four demo cameras.
  - Send only outside-marking violations to the UPT K3L Telegram group to avoid lot-full noise.
- Evidence.
  - 42 API tests, 6 web tests, 17 detector tests, contracts check, and web build pass.
  - Public page, demo page, and public API health return 200.
  - Aula Barat shows 14 free of 16 painted bays; the white car is red and the empty top row is green.
  - Per-card live camera opens only that card and closes again; the global live mode is gone.
  - Telegram test message and violation photo delivered to UPT K3L PARKIR ITB; no delivery failure after the proxy and retry fix.
- Next. Run the demo, then restore slot_overlap_threshold 0.5 and violation_minutes 3 in /admin/ambang. Rotate the Telegram bot token after the demo and draw real bays for the other cameras when production footage is available.

### 2026-12-10 — Postgres persistence and server deployment

- Goal. Integrate the newest main with Supabase persistence and run the app with a local Postgres database on webos.
- Actions.
  - Inspected Atthar's Supabase integration commit on main.
  - Added a Postgres 18 service and volume to the Podman deployment.
  - Generated matching POSTGRES_PASSWORD and DATABASE_URL on the server without printing them.
  - Rebuilt and started markisha-db, markisha-api and markisha-web.
  - Ran the Postgres store restart test inside the API container.
  - Created PR #11 for the database deployment and detector permission fix.
  - Retried the YOLO26m ONNX export as the host user.
- Decisions.
  - Use local Postgres on the server for a fully self-hosted deployment.
  - Keep Supabase supported by changing DATABASE_URL to the Session pooler URI.
  - Run the detector as UID 1000 so it can write the model and samples into bind mounts.
  - Keep the API as a single instance because it holds the working set in memory.
- Evidence.
  - markisha-db is healthy and contains 4 lots, 110 slots and 4 demo users.
  - The Postgres store restart test passed inside markisha-api.
  - markisha-api is listening on Postgres and markisha-web returned HTTP 200.
  - PR #11 https://github.com/attharfirdaus/markisha/pull/11.
- Next. Finish the ONNX export, add the three demo clips, start the detector, create the Cloudflare tunnel token for markisha.hiiamanop.my.id, and merge PR #11.

### 2026-12-10 — Podman deployment on webos and app onboarding

- Goal. Deploy Markisha on the user's home server and explain how the app is used and managed.
- Actions.
  - Inspected webos: Fedora 45, Ryzen 5 5600, 31 GB RAM, 835 GB free, Podman 6.2.1.
  - Added multi-stage Podman deployment files and a dedicated markisha network.
  - Built and started markisha-api and markisha-web on 127.0.0.1:3100, isolated from Telaah.
  - Verified the public page, API data and admin login over an SSH tunnel.
  - Started the YOLO26m ONNX model export on the server.
  - Created deployment PR #10.
- Decisions.
  - Use markisha.hiiamanop.my.id, not the apex, because Telaah already uses telaah.hiiamanop.my.id.
  - Keep the detector and Cloudflare tunnel as optional profiles until the clips and token exist.
  - Keep the in-memory API for the demo and treat Postgres persistence as separate work.
  - Use host port 3100 so Telaah keeps 3000 and 8001.
- Evidence.
  - PR #10 https://github.com/attharfirdaus/markisha/pull/10.
  - markisha-api and markisha-web containers are running on webos.
  - Public page returned HTTP 200 and admin login with k3l succeeded over the SSH tunnel.
  - Model export started in the detector container; demo clips are still missing.
- Next. Add the three demo clips, finish the ONNX export, create the Cloudflare tunnel token for markisha.hiiamanop.my.id, and merge PR #10.

### 2026-12-10 — CV detector progress check and delivery tracking

- Goal. Check the CV tickets after the detector PR merged, verify the code, and update Jira and the delivery log.
- Actions.
  - Inspected the CV tickets and GitHub PR #7.
  - Verified PR #7 merged to main as fb069cb with feature commit d8c40e0.
  - Ran 17 detector tests, 6 web tests and the web production build; all passed.
  - Moved SCRUM-6, SCRUM-7 and SCRUM-8 to Done and SCRUM-18 to In Progress; left SCRUM-19 To Do.
  - Added artifact and pr-7 labels plus progress comments to all five CV tickets.
  - Updated docs/delivery-log.md and merged PR #8 as 1752fb1.
- Decisions.
  - CV-01, CV-02 and CV-03 are complete.
  - CV-04 is partial because explicit G1/G2 simulation and the low-confidence block marker are still missing.
  - CV-TEST remains To Do because the F1 and occlusion evaluation has not been built.
- Evidence.
  - PR #7 https://github.com/attharfirdaus/markisha/pull/7 merged as fb069cb, feature commit d8c40e0.
  - PR #8 https://github.com/attharfirdaus/markisha/pull/8 merged as 1752fb1.
  - 17 detector tests and 6 web tests passed; web production build passed.
  - ADR 0003 and the CV rows in docs/delivery-log.md.
- Next. Finish CV-04 G1/G2 simulation and the low-confidence marker, then build the CV-TEST F1 and occlusion evaluation.

### 2026-12-09 — Record reconciliation

- Goal. Bring Markisha into PIR with an accurate project record.
- Actions.
  - Read the repository README, PRD headings, ADRs, and delivery log.
  - Recorded the architecture, constraints, decisions, and delivered work through PR #5.
- Evidence.
  - `README.md` documents the monorepo, scripts, and folder map.
  - `docs/delivery-log.md` records the merged work through SCRUM-25 and commit `d2868d5`.
- Next. Keep this record aligned with the repository delivery log.
