# Project State — current coordination snapshot

**Date:** 2026-11-30. **Weekday split per-column percentages LIVE on locked Netlify; 23-city same-release PASS.** Historical Neon cutover `GLOBAL_CUTOVER=YES`; four-hour Git-only updates unchanged. `DST_EXTRA_CORRECTION=NOT_REQUIRED` (status label only; research selector remains disabled); live active-alert status uncertified. English/trend/SEO LIVE. C6 stabilization tracked separately.
Latest accepted research transition: **ASK-CORRECTIVE-CANDIDATE-PASS-2026-12-15**. Production snapshot above remains the prior recorded state; this research checkpoint does not change it.

## Working instructions

1. Read this root file and [CHANGELOG.md](CHANGELOG.md) before repository work. This file governs current coordination; newer accepted repository checkpoints govern older chat memory.
2. Verify the relevant immutable commits, actual Actions runs and proof artifacts before technical action. A successful research job does not prove production deployment or a release PASS.
3. Keep production, development/WIP, historical reference, backfill, casualty and Neon/persistence tracks separate. Do not overwrite another worker's commits, force-push shared branches, expose credentials or infer a production change from research.
4. Keep unresolved blockers, track status and next tasks **outside** the history markers below. Put detailed accepted checkpoints inside them, newest first; retain the latest checkpoint. Prepend brief accepted transitions inside CHANGELOG's markers. Full evidence belongs in immutable archives or proof files.
5. Aim for **5–8 KiB** here and **5–10 recent transitions** in CHANGELOG. UTF-8 byte gate: ≤12,288 PASS; 12,289–16,384 WARNING; >16,384 FAIL. Before an oversized update, run `python scripts/coordination_docs.py archive --dry-run`, then `archive` on a separate branch. See [maintenance instructions](docs/coordination-maintenance.md).
6. Never load entire historical archives, large JSON/SQL dumps or full Actions logs into Work context. Search an exact checkpoint ID and read bounded lines. Save reproducible work promptly; recover interrupted commits before new research.

## Current tracks and open release gates

- **Ask data:** LIVE locked Netlify `6b21033a428d5f71e0b06fb2`; archive/HUD fixes PASS in candidate only. Owner GO conditional; **HOLD**: real protected preview retest absent, production D1/Worker integration, monthly pin and final exact release QA pending. Test journal/90-day cron configured; physical purge pending. Production journal OFF.

- **Late-month KPI fix DRAFT:** PR #269 offline 23-city PASS; valid early-month data falls outside daily28. Production still affected. Review UI release next; five older monthly histories retain aggregate precision and no daily maximum outside index coverage.
- **Historical production cutover/C3:** PR #78 accepted GLOBAL_CUTOVER=YES for historical JSON; owner-gated Netlify #43496568449 and Git #43497605769 SUCCESS, 23-city KPI/CSV/browser PASS. Not active-alert live status.
- **Neon capacity/backup:** 3/10 branches remain (live + 2 ancestors); six archived leaves removed by owner. Independent encrypted backup pending; PITR 6h; native snapshot rejected for live non-root branch. No branch consolidation or recovery test yet.
- **Sevastopol C6 boundary fix:** PRs #261/#260 merged; exact pinned collector active for next cycle; offline PASS, physical publication pending. Last successful C6 #46123335756, failed #46151335220. No Netlify deploy.
- **Scheduled C2/C6:** backup scheduler PR #224 merged; owner PAT saved as Netlify secret, backup enabled in isolated deploy `6b02b299b68451c6ef022581` READY (cron :47 UTC hourly). Seven actual checks verified; fallback dispatch pending. #44850889425 last confirmed data publish; #44905215404 writer/readback PASS but Git-only publish blocked after concurrent UI PR #219. PR #221 merged `main@8eba3cd7`, UI-only race recovery offline 8+12 tests PASS (#44950124198), no Netlify. Physical repeat-cycle proof pending; `C6_STABILIZATION=OPEN`; 4h cron delivery unreliable (`C6_SCHEDULE_RELIABILITY=OPEN`).
- **UI/SEO LIVE:** PR #194 bilingual archive/trends (936 sitemap URLs); Netlify locked, #43875088810 PASS. Monthly cron OFF.

- **Weekday UI LIVE:** PR #201 and correction PR #229 (based on PR #226), site-prod@49abd7a, Netlify `6b02d5edba0ff97b80b83052` READY/published/locked. Exact 5 JS/CSS and UA/EN markers, 23-city release parity independently PASS #45018970389. Per-weekday-bar hover/tap gives hours and its own percentages. C2/Neon unchanged; main release Actions #45018819545 published/relocked successfully but overall FAILED at byte-exact HTML smoke (Netlify-injected bytes); no redeploy required.
- **Active23 UI LIVE:** PR #219, source-bound current day and URL rollover verified #44906316130; present in newer locked Netlify `6b02d5edba0ff97b80b83052`. Source-at-capture only.
- **Archived preview:** PR #208 not production; #214 released via #217.
- **DST VERIFIED; extra correction NOT REQUIRED:** #43706909819 confirms eight correct witnesses and three stale UIDs already excluded from calculations; research selector stays disabled, no Neon mutation.


## Concrete next tasks

0. Verify next real C6 run with the new Sevastopol parser: all 23 receipts, writer/readback, Git-only publish and zero Netlify. Do not mark physical proof PASS before evidence.
1. Verify actual Netlify `c6-backup` scheduled invocation and, once both age gates permit, one owner-actor `c6_run_now` C2→Neon→Git-only publish. Production Netlify must remain locked; GitHub cron remains active but unreliable. Verify next physical 23-city C2→Git cycles after UI-race fix PR #221: writer, 21/21 continuity, reader, Git-only publication and zero Netlify. A change in data/non-UI files blocks stale publication; next scheduled cycle or separately owner-triggered `c6_run_now` collects anew. Keep stabilization OPEN.
2. Monitor Active23 current-day rows after subsequent Git-only cycles, including URL rollover, 23-city parity, stale unclosed cap, clear behavior and trend; no regular Netlify deploys.
3. DST: no further activation/promotion. Preserve the source UTC fix and exact C2 canonical selector; in the next **scheduled** 23-city proof, verify the same eight witnesses and that three stale UIDs remain absent from calculations. Do not delete physical Neon evidence or enable the superseded research selector in PR #182.
4. UI/SEO: archive and trend LIVE, Netlify locked. Investigate strict HTML post-smoke #43874825782 without unnecessary deploy. Monthly automation requires separate owner GO; preserve four-hour Git updates.
5. Verify weekday split after next scheduled 23-city Git-only refresh; preserve release-manifest binding, zero Netlify auto-deploy and percentage denominators per weekday bar. Investigate Netlify-injected HTML strict byte-comparison smoke without redeploy.
6. Mark C6 stabilization CLOSED only after repeat-cycle proof; keep casualty/backfill separate.
7. Prepare encrypted independent PostgreSQL 18 logical backup, dedicated read-only role, owner-managed GitHub secret and offline-held encryption key; verify isolated restore and free-tier transfer/storage budget before activation. Keep live branch and both ancestors untouched.

## Latest accepted checkpoint — full text

<!-- coordination:history:start -->
## ASK-CORRECTIVE-CANDIDATE-PASS-2026-12-15
- `77f7245c`, #49548977457 PASS, proof #16885015067; 415 months/46 November pages, 6 tour and 705 Ask browser checks. Real HUD #49549364001 PASS. Retest audit #49549106597: zero new attempts; prod D1 absent. No release.


## ASK-DIAGNOSTICS-PREVIEW-LIVE-2026-12-15 — research only
- WIP `8714dac1`, #49542877686 SUCCESS: 1330 calculation, 57 journal, 56 attempt, 705 browser checks, 1 real model exact owner query; native D1 and Worker update PASS. 3 live-byte witnesses, 1986 unchanged. Proof #16881710202 SHA256 `a349a60a5121be21a374f676feee3c06fe96ad0a349b86a241acd17308b82732`. Pre-model verified-attempt logging and distinct failure codes; no security bypass. Actual owner browser retest pending; pre-Worker failures cannot be stored server-side. No production, Netlify or Neon changes.


## ASK-CLEAR-ORDINAL-PREVIEW-LIVE-2026-12-15 — research only
- Owner reported penultimate clear-day question incorrectly answered latest. WIP@f13080aa: optional ordinal 1–100 for verified clear days/weekends, independent rank guard, explicit insufficient-match answer. #49533743722 SUCCESS: 1330 calculation checks across 23 cities, 57 journal regression, 9 real model cases, 445 mocked browser checks, 4 exact live byte witnesses, 1985 unchanged files. Proof #16877691769 SHA256 `12d806d741e83434856d93700082776300112a65195e6f73fe6620104853dee4`. Kyiv second-latest clear day Aug21 2026 on Dec13 cutoff. Existing journal preview Worker updated; route, EU D1 binding and purge schedule verified unchanged. Human retest pending. Production site-prod@78840214, Netlify and Neon unchanged; include in combined corrective QA.


## ASK-SINGLE-CHALLENGE-PREVIEW-LIVE-2026-12-15 — research only
- Owner reported two bot checks. WIP@23ce1a4 removes example auto-submit, uses explicit Turnstile execution once per deliberate submit, removes widget after token; server verification unchanged. #49524260184 SUCCESS: 349 mocked browser checks, 3 exact live files, 1986 unchanged; proof #16871450578 SHA256 `e0eb6337c34e76965401b6d9556b8729b91e2fa0c3dadf601fe683f25c274fc5`. Actual user retest pending; include in combined corrective release. No production, Worker or Neon changes.


## ASK-JOURNAL-NATIVE-PREVIEW-LIVE-2026-12-15 — research only
- Owner GO for integration. Research@28829c62, #49519786548 verify job PASS: 57 SQLite, 18 actual Worker-bound EU D1, 5 real-origin rejection, 289 mocked browser checks (UA/EN, desktop/mobile); proof #16869340362 SHA256 `aa3d988cb814171f986fbed2761b81d35c7fc60cb4118f8b8c385512a8668acc`. Temporary native proof Worker removed, synthetic rows cleaned. Separate `air-alerts-ask-journal-preview` Worker uses `air-alerts-ask-journal-test` only; no public read, notice gate, negative feedback, longest-alert operation. Daily 03:17 UTC purge configured/read back; handler verified on native D1 with simulated event, first physical scheduled event pending. Initial Pages deploy job rejected before steps; established WIP@da816b2 #49520248361 SUCCESS, proof #16869100859, six live byte witnesses, 1983 unchanged files. Real human query/report/feedback retest pending. Production Worker, site-prod, Netlify, Neon unchanged. Next: owner preview test and separately approved combined archive/tutorial/longest/journal correction.


## ASK-D1-STORAGE-PASS-2026-12-15
- #49518462038 PASS: EU test D1 created, 27 real REST checks, synthetic rows cleaned to zero; proof #16868045958. Native Worker binding/browser and purge cron remain unverified. No production changes.


<!-- coordination:history:end -->

## Evidence and documentation maintenance

- [Complete archive index and integrity](docs/coordination-archive/README.md): exact previous roots, original large historical blobs and dated snapshots; [machine manifest](docs/coordination-archive/manifest.json).
- [Maintenance contract and CLI](docs/coordination-maintenance.md). CI verifies byte limits, exact historical record coverage and immutable archives. Automatic archival proposes a PR only; no direct main push or auto-merge.
- **DOC-AUTO-MAINTENANCE-MERGE-02:** [PR #34](https://github.com/olegbalakin-cmyk/kyiv-air-alerts-grafana/pull/34) merged at `main@3735f359d2bfa3310cc7f9fd46f9c8f3a2af0e8f`; [Actions 41202336197](https://github.com/olegbalakin-cmyk/kyiv-air-alerts-grafana/actions/runs/41202336197) SUCCESS on main (unit tests, byte gate, archive integrity and dry-run). Roots: PROJECT_STATE **7,990 B**, CHANGELOG **7,127 B** at merge; 10 records / 8 unique checkpoint IDs archived with hashes. Main-only PR-proposal job is now active but no over-threshold PR-creation attempt yet; bot permission remains unproven. No required status checks/rulesets; protection unchanged. CLI/patch fallback remains available. This documentation checkpoint is not a Neon release.
