# Project State — current coordination snapshot

**Date:** 2026-12-16. **Ask hybrid LIVE; Netlify locked.** `GLOBAL_CUTOVER=YES`; four-hour Git-only updates unchanged; `DST_EXTRA_CORRECTION=NOT_REQUIRED`, research selector disabled.
Latest accepted transition: **ASK-HYBRID-LIVE-2026-12-16**.

## Working instructions

1. Read this root file and [CHANGELOG.md](CHANGELOG.md) before repository work. This file governs current coordination; newer accepted repository checkpoints govern older chat memory.
2. Verify the relevant immutable commits, actual Actions runs and proof artifacts before technical action. A successful research job does not prove production deployment or a release PASS.
3. Keep production, development/WIP, historical reference, backfill, casualty and Neon/persistence tracks separate. Do not overwrite another worker's commits, force-push shared branches, expose credentials or infer a production change from research.
4. Keep unresolved blockers, track status and next tasks **outside** the history markers below. Put detailed accepted checkpoints inside them, newest first; retain the latest checkpoint. Prepend brief accepted transitions inside CHANGELOG's markers. Full evidence belongs in immutable archives or proof files.
5. Aim for **5–8 KiB** here and **5–10 recent transitions** in CHANGELOG. UTF-8 byte gate: ≤12,288 PASS; 12,289–16,384 WARNING; >16,384 FAIL. Before an oversized update, run `python scripts/coordination_docs.py archive --dry-run`, then `archive` on a separate branch. See [maintenance instructions](docs/coordination-maintenance.md).
6. Never load entire historical archives, large JSON/SQL dumps or full Actions logs into Work context. Search an exact checkpoint ID and read bounded lines. Save reproducible work promptly; recover interrupted commits before new research.

## Current tracks and open release gates

- **Ask LIVE** on locked Netlify 6b228df0d752650278727dc5. Multilingual questions, UK/EN answers, random examples, full-history weekday means, 23-city ranking and contextual city/metric/period prompts. In-memory context lasts 10 minutes with up to three follow-ups. Protected positive production dialogue/feedback, physical 90-day purge and next actual monthly update pending.

- **Late-month KPI fix LIVE:** included in December combined PR #275; #269 superseded. Five older monthly histories retain aggregate precision and no daily maximum outside index coverage.
- **Historical production cutover/C3:** PR #78 accepted GLOBAL_CUTOVER=YES for historical JSON; owner-gated Netlify #43496568449 and Git #43497605769 SUCCESS, 23-city KPI/CSV/browser PASS. Not active-alert live status.
- **Neon capacity/backup:** 3/10 branches remain (live + 2 ancestors); six archived leaves removed by owner. Independent encrypted backup pending; PITR 6h; native snapshot rejected for live non-root branch. No branch consolidation or recovery test yet.
- **Sevastopol C6 boundary fix:** PRs #261/#260 merged; exact pinned collector active for next cycle; offline PASS, physical publication pending. Last successful C6 #46123335756, failed #46151335220. No Netlify deploy.
- **Scheduled C2/C6:** backup scheduler PR #224 merged; owner PAT saved as Netlify secret, backup enabled in isolated deploy `6b02b299b68451c6ef022581` READY (cron :47 UTC hourly). Seven actual checks verified; fallback dispatch pending. #44850889425 last confirmed data publish; #44905215404 writer/readback PASS but Git-only publish blocked after concurrent UI PR #219. PR #221 merged `main@8eba3cd7`, UI-only race recovery offline 8+12 tests PASS (#44950124198), no Netlify. Physical repeat-cycle proof pending; `C6_STABILIZATION=OPEN`; 4h cron delivery unreliable (`C6_SCHEDULE_RELIABILITY=OPEN`).
- **UI/SEO LIVE:** bilingual archive/trends; December #275 and corrective #49551757984 PASS. Monthly guarded automation approved and enabled #274; 28-blob multilingual pin simulated successfully #49557252001 and exact proof reused #49557935552; integration in this PR; next physical month-addition proof pending.

- **Weekday UI LIVE:** PR #201 and correction PR #229 (based on PR #226), site-prod@49abd7a, Netlify `6b02d5edba0ff97b80b83052` READY/published/locked. Exact 5 JS/CSS and UA/EN markers, 23-city release parity independently PASS #45018970389. Per-weekday-bar hover/tap gives hours and its own percentages. C2/Neon unchanged; main release Actions #45018819545 published/relocked successfully but overall FAILED at byte-exact HTML smoke (Netlify-injected bytes); no redeploy required.
- **Active23 UI LIVE:** PR #219, source-bound current day and URL rollover verified #44906316130; present in newer locked Netlify `6b02d5edba0ff97b80b83052`. Source-at-capture only.
- **Archived preview:** PR #208 not production; #214 released via #217.
- **DST VERIFIED; extra correction NOT REQUIRED:** #43706909819 confirms eight correct witnesses and three stale UIDs already excluded from calculations; research selector stays disabled, no Neon mutation.


## Concrete next tasks

- Recheck Bing after release. Test new wording before widening support.

0. Verify next real C6 run with the new Sevastopol parser: all 23 receipts, writer/readback, Git-only publish and zero Netlify. Do not mark physical proof PASS before evidence.
1. Verify actual Netlify `c6-backup` scheduled invocation and, once both age gates permit, one owner-actor `c6_run_now` C2→Neon→Git-only publish. Production Netlify must remain locked; GitHub cron remains active but unreliable. Verify next physical 23-city C2→Git cycles after UI-race fix PR #221: writer, 21/21 continuity, reader, Git-only publication and zero Netlify. A change in data/non-UI files blocks stale publication; next scheduled cycle or separately owner-triggered `c6_run_now` collects anew. Keep stabilization OPEN.
2. Monitor Active23 current-day rows after subsequent Git-only cycles, including URL rollover, 23-city parity, stale unclosed cap, clear behavior and trend; no regular Netlify deploys.
3. DST: no further activation/promotion. Preserve the source UTC fix and exact C2 canonical selector; in the next **scheduled** 23-city proof, verify the same eight witnesses and that three stale UIDs remain absent from calculations. Do not delete physical Neon evidence or enable the superseded research selector in PR #182.
4. UI/SEO: preserve 415-month archive, Ask runtime and monthly frontend pin; verify next physical monthly addition and no routine Netlify deployments.
5. Verify weekday split after next scheduled 23-city Git-only refresh; preserve release-manifest binding, zero Netlify auto-deploy and percentage denominators per weekday bar. Investigate Netlify-injected HTML strict byte-comparison smoke without redeploy.
6. Mark C6 stabilization CLOSED only after repeat-cycle proof; keep casualty/backfill separate.
7. Prepare encrypted independent PostgreSQL 18 logical backup, dedicated read-only role, owner-managed GitHub secret and offline-held encryption key; verify isolated restore and free-tier transfer/storage budget before activation. Keep live branch and both ancestors untouched.

## Latest accepted checkpoint — full text

<!-- coordination:history:start -->
## ASK-HYBRID-LIVE-2026-12-16
- Owner GO. site-prod@61ff2931, #49803187630 published, #49804128802 PASS, Netlify 6b228df0d752650278727dc5 READY+locked. Records, guarded day/month calculations and UK/EN SEO. Proof #17003392519 SHA256 3dd254feffcffad932570b37423caee08cee3b4f40f60cab5e238eb5028927ed.


## ASK-RECORDS-SEO-PREVIEW-2026-12-16 — preview only
- WIP@3af7c541, #49775535683 SUCCESS, proof #16986928021 SHA256 567161c9779ff67dad084410f4f0f39de7e9b3a2f840601d57eaaab5ef78570b. Full calendar day/week/month/year records, tied extrema, bilingual metadata, accessible logo heading and WebSite/Dataset JSON-LD. 284 metric comparisons, UK/EN desktop/mobile using mocked inference, six live byte checks PASS. 1983 files unchanged. Preview Worker only. Production UTF-8 headers and OG titles verified.

## ASK-CONTEXT-PRODUCTION-LIVE-2026-12-15
- Owner GO. site-prod@988c0305 from fd48ff97, #49653919481 SUCCESS, proof #16933831803 SHA256 fc7cd69b0f06518a116d068d307c7bae1ff133e77ca2a5269090334f556789fa. Netlify 6b21b429d59c4567d5c88af6 published READY and locked. Five files changed, 1007 unchanged. 56 asset and 50 page checks, UK/EN browser and tour PASS. Verified preview #16932780223, 6 model cases, 1225 mocked browser checks. Production Worker promoted, nullable D1 diagnostic columns verified, bindings and cron unchanged. 28-blob monthly pin and simulation PASS. No Neon or data changes.

## ASK-CONTEXT-CLARIFICATION-PREVIEW-LIVE-2026-12-15 — research only
- Candidate `fix/ask-context-clarification-20261215@6c042318`, #49649886992 verify SUCCESS; proof #16932780223 SHA256 `9c481076f7ef6fc81b7cfbf5ff64e0bb4dbfe8bb8bdb541c5d80ef41c64f9d80`. 92 context + 578 weekday + 1330 ordinal + 152 multilingual + 120 SQLite + 1225 browser checks PASS; 6 real synthetic model cases PASS (free quota gate). Test Worker + isolated D1 additive nullable diagnostic field updated; prior 90-day retention, Turnstile/rate gates unchanged. Branch Pages job denied before steps; exact tested Pages artifact #16932730276 republished via WIP@738737b3 #49650381984 SUCCESS, five live SHA witnesses, 1984 other files preserved; randomized examples and full-history weekday fix included. No production, Netlify, Neon, C6 or site-prod mutation by this track. User human positive retest pending; no production promotion without separate GO.


## ASK-MULTILINGUAL-PRODUCTION-LIVE-2026-12-15
- `site-prod@49aa657f`, #49557935552 SUCCESS; proof #16886469920 SHA256 `421118d86d409ef3f225c4d3a014f6d99d8ac542b839569de73ac4581b865451`. Netlify `6b2148e295f518fca04df7a4` published READY+locked, one deploy. 5 files changed, 1007 unchanged; 56 asset/50 page witnesses; UA/EN live tour PASS; existing Worker code-only promotion, CORS/protection PASS. Monthly 28-blob repin and simulated 46-page addition PASS. No D1/Neon/C6/data mutation; protected positive multilingual prod retest pending.


## ASK-MULTILINGUAL-PREVIEW-LIVE-2026-12-15 — research only
- `WIP@450b32d4`, #49554663128 SUCCESS; proof #16887620392 SHA256 `62e4f5cd372d6d406018a8ffd4a74fd5f6580f3e0599bfcac2707d808080304b`. Polish/Czech/German/French/Spanish/Russian input; UA/EN answers unchanged. Shared calendar/rank cues, 152 new unit checks, 14 real model cases across 8 languages, 837 browser checks, existing 23-city/diagnostic tests PASS. Five live byte witnesses, 1984 files unchanged. Test Worker updated, D1 and protection retained. Other languages best effort; real human preview retest pending. Production, Netlify, Neon unchanged.


## ASK-CORRECTIVE-PRODUCTION-LIVE-2026-12-15
- `site-prod@2e376fea`, #49551757984 SUCCESS; proof #16885162083. 415 months/46 November pages, 56 asset and 50 page witnesses, UA/EN tour PASS; journal runtime #49550909169 PASS. No C6/Neon changes.


<!-- coordination:history:end -->

## Evidence and documentation maintenance

- [Complete archive index and integrity](docs/coordination-archive/README.md): exact previous roots, original large historical blobs and dated snapshots; [machine manifest](docs/coordination-archive/manifest.json).
- [Maintenance contract and CLI](docs/coordination-maintenance.md). CI verifies byte limits, exact historical record coverage and immutable archives. Automatic archival proposes a PR only; no direct main push or auto-merge.
- **DOC-AUTO-MAINTENANCE-MERGE-02:** [PR #34](https://github.com/olegbalakin-cmyk/kyiv-air-alerts-grafana/pull/34) merged at `main@3735f359d2bfa3310cc7f9fd46f9c8f3a2af0e8f`; [Actions 41202336197](https://github.com/olegbalakin-cmyk/kyiv-air-alerts-grafana/actions/runs/41202336197) SUCCESS on main (unit tests, byte gate, archive integrity and dry-run). Roots: PROJECT_STATE **7,990 B**, CHANGELOG **7,127 B** at merge; 10 records / 8 unique checkpoint IDs archived with hashes. Main-only PR-proposal job is now active but no over-threshold PR-creation attempt yet; bot permission remains unproven. No required status checks/rulesets; protection unchanged. CLI/patch fallback remains available. This documentation checkpoint is not a Neon release.
