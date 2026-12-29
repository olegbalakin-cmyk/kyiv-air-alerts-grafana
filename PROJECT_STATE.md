# Project State — current coordination snapshot

**Date:** 2026-12-29. **Ask hybrid LIVE; Netlify locked.** `GLOBAL_CUTOVER=YES`; four-hour Git-only updates unchanged; `DST_EXTRA_CORRECTION=NOT_REQUIRED`, research selector disabled.
Latest verified offline checkpoint: **SEVINFO92-ANCHORED-RESERVE-MERGED-PHYSICAL-PENDING-2026-12-29**. Latest accepted production transition: **DAILY28-COMPARISON-LIVE-2026-12-24**.

## Working instructions

1. Read this root file and [CHANGELOG.md](CHANGELOG.md) before repository work. This file governs current coordination; newer accepted repository checkpoints govern older chat memory.
2. Verify the relevant immutable commits, actual Actions runs and proof artifacts before technical action. A successful research job does not prove production deployment or a release PASS.
3. Keep production, development/WIP, historical reference, backfill, casualty and Neon/persistence tracks separate. Do not overwrite another worker's commits, force-push shared branches, expose credentials or infer a production change from research.
4. Keep unresolved blockers, track status and next tasks **outside** the history markers below. Put detailed accepted checkpoints inside them, newest first; retain the latest checkpoint. Prepend brief accepted transitions inside CHANGELOG's markers. Full evidence belongs in immutable archives or proof files.
5. Aim for **5–8 KiB** here and **5–10 recent transitions** in CHANGELOG. UTF-8 byte gate: ≤12,288 PASS; 12,289–16,384 WARNING; >16,384 FAIL. Before an oversized update, run `python scripts/coordination_docs.py archive --dry-run`, then `archive` on a separate branch. See [maintenance instructions](docs/coordination-maintenance.md).
6. Never load entire historical archives, large JSON/SQL dumps or full Actions logs into Work context. Search an exact checkpoint ID and read bounded lines. Save reproducible work promptly; recover interrupted commits before new research.

## Current tracks and open release gates

- **C6 exact retry fix VERIFIED:** #325; physical C2/C6 #52501489612 SUCCESS. Preserve read-only exact membership and mutation gates.

- **Sevastopol conditional reserve MERGED/ACTIVE IN CODE:** #328, Sevinfo92 only on primary failure; anchored missing-boundary proof required. Full outage/ambiguity fails closed. Offline integrated proof PASS, post-merge physical cycle pending; no Netlify deploy.

- **Historical gap repair LIVE:** #312/#314; manual C6 #50339076703 corrected 27 conflicts in 15 cities (652.544 excess hours); Neon readback and Git-only publish PASS, live November table 23 cities. Static archive refreshed 2026-12-20.

- **Ask episode records LIVE:** shortest/longest/first/last completed episodes, UK/EN; C6 #50288800607 published; Worker/site release #50310385303 PASS.

- **Daily forecast tooltip LIVE:** integer daily counts and localized duration labels; raw values and longer-period means unchanged, #50310385303 PASS.

- **Ask LIVE** on locked Netlify 6b2d36b6811862f7a643440c. Multilingual questions, UK/EN answers, random examples with model-free exact matches, full-history weekday means, 23-city ranking and contextual city/metric/period prompts. In-memory context lasts 10 minutes with up to three follow-ups. Protected positive production dialogue/feedback, physical 90-day purge and next actual monthly update pending.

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

- Historical gap repair: monitor next scheduled cycle for recurrence; static archive refresh LIVE. Preserve physical Neon evidence.

- Ask episode records: LIVE; positive human Turnstile retest and next routine C6 proof pending.

- Daily forecast tooltip: LIVE; monitor daily integer display and retain raw precision.

- Recheck Bing after recrawl. Monthly pin refreshed for 28 blobs in PR #300. Test new wording before widening support.

0. Verify first post-#328 real C2/C6: 23 receipts, reserve diagnostic (no request on healthy primary), independent reader, Active23, Git-only publish and zero Netlify. Do not induce production outage. 
1. Verify actual Netlify `c6-backup` scheduled invocation and, once both age gates permit, one owner-actor `c6_run_now` C2→Neon→Git-only publish. Production Netlify must remain locked; GitHub cron remains active but unreliable. Verify next physical 23-city C2→Git cycles after UI-race fix PR #221: writer, 21/21 continuity, reader, Git-only publication and zero Netlify. Data/non-UI drift blocks publication; collect anew next cycle or owner `c6_run_now`. Stabilization OPEN.
2. Monitor Active23 current-day rows after subsequent Git-only cycles, including URL rollover, 23-city parity, stale unclosed cap, clear behavior and trend; no regular Netlify deploys.
3. DST: no further activation/promotion. Preserve the source UTC fix and exact C2 canonical selector; in the next **scheduled** 23-city proof, verify the same eight witnesses and that three stale UIDs remain absent from calculations. Do not delete physical Neon evidence or enable the superseded research selector in PR #182.
4. UI/SEO: preserve 415-month archive, Ask runtime and monthly frontend pin; verify next physical monthly addition and no routine Netlify deployments.
5. Verify weekday split after next scheduled 23-city Git-only refresh; preserve release-manifest binding, zero Netlify auto-deploy and percentage denominators per weekday bar. Investigate Netlify-injected HTML strict byte-comparison smoke without redeploy.
6. Mark C6 stabilization CLOSED only after repeat-cycle proof; keep casualty/backfill separate.
7. Prepare encrypted independent PostgreSQL 18 logical backup, dedicated read-only role, owner-managed GitHub secret and offline-held encryption key; verify isolated restore and free-tier transfer/storage budget before activation. Keep live branch and both ancestors untouched.

## Latest accepted checkpoint — full text

<!-- coordination:history:start -->
## SEVINFO92-ANCHORED-RESERVE-MERGED-PHYSICAL-PENDING-2026-12-29
- Owner GO; PR #328 merged `main@7802b0a52af7785d6c25b4f2875c96e59988f108`. Audit #327: Sevinfo92 45/48 matched, STV 37/48. Proof #52510104862 SUCCESS (35 integration + 9 independent pinned-reader tests; artifact 18138539200 SHA256 `8f3f08e29becaa8a39bf25e37a05bbb641d6410310df17d917e75380e173e7dc`); applicable regressions PASS. Replayed real prior C2 artifact 18138671700, 23/23, no reserve requests on healthy primary. C2/C6 use reserve only for source failure and uniquely anchored missing boundary; independent proof and Active23 gate, retained repair replay without reserve request. Entire outage or ambiguity fails closed; no wholesale fallback publication. Previous physical C6 #52501489612 SUCCESS (writer/reader, six JSON and Git-only publish); post-#328 physical cycle pending after requested owner dispatch. No Netlify deploy, no direct Neon or site-prod mutation.

## C6-EXACT-RETRY-READER-MERGED-PHYSICAL-PENDING-2026-12-29
- Owner GO; #325 merged `main@0f5589d43b53f885db193d1ac354dfc45f6cef84`, offline #52501180412/#52501180231/#52501180261/#52501180291/#52501180350 PASS. Incident #52437358751 artifacts 18111510837/18111446181: 38,657 episodes already persisted, null run ID, reader discarded prior exact-corpus commit. Local 8 tests incl. actual C2 bundle with synthetic readback PASS. Pinned-reader compatibility resolves real committed same-branch/corpus cutoff; exact membership and mutation gates retained. Owner `c6_run_now` #52501489612 started; physical readback, publication and exact no-op repeat proof PENDING. Last verified Active23 #52427863568 03:48 Kyiv, 23 cities. No Netlify deploy or writer change.

<!-- coordination:history:end -->

## Evidence and documentation maintenance

- [Complete archive index and integrity](docs/coordination-archive/README.md): exact previous roots, original large historical blobs and dated snapshots; [machine manifest](docs/coordination-archive/manifest.json).
- [Maintenance contract and CLI](docs/coordination-maintenance.md). CI verifies byte limits, exact historical record coverage and immutable archives. Automatic archival proposes a PR only; no direct main push or auto-merge.
- **DOC-AUTO-MAINTENANCE-MERGE-02:** [PR #34](https://github.com/olegbalakin-cmyk/kyiv-air-alerts-grafana/pull/34) merged at `main@3735f359d2bfa3310cc7f9fd46f9c8f3a2af0e8f`; [Actions 41202336197](https://github.com/olegbalakin-cmyk/kyiv-air-alerts-grafana/actions/runs/41202336197) SUCCESS on main (unit tests, byte gate, archive integrity and dry-run). Roots: PROJECT_STATE **7,990 B**, CHANGELOG **7,127 B** at merge; 10 records / 8 unique checkpoint IDs archived with hashes. Main-only PR-proposal job is now active but no over-threshold PR-creation attempt yet; bot permission remains unproven. No required status checks/rulesets; protection unchanged. CLI/patch fallback remains available. This documentation checkpoint is not a Neon release.
