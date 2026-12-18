# Project State — current coordination snapshot

**Date:** 2026-12-18. **Ask hybrid LIVE; Netlify locked.** `GLOBAL_CUTOVER=YES`; four-hour Git-only updates unchanged; `DST_EXTRA_CORRECTION=NOT_REQUIRED`, research selector disabled.
Latest accepted transition: **ASK-EPISODE-RECORDS-DAILY-FORECAST-LIVE-2026-12-18**.

## Working instructions

1. Read this root file and [CHANGELOG.md](CHANGELOG.md) before repository work. This file governs current coordination; newer accepted repository checkpoints govern older chat memory.
2. Verify the relevant immutable commits, actual Actions runs and proof artifacts before technical action. A successful research job does not prove production deployment or a release PASS.
3. Keep production, development/WIP, historical reference, backfill, casualty and Neon/persistence tracks separate. Do not overwrite another worker's commits, force-push shared branches, expose credentials or infer a production change from research.
4. Keep unresolved blockers, track status and next tasks **outside** the history markers below. Put detailed accepted checkpoints inside them, newest first; retain the latest checkpoint. Prepend brief accepted transitions inside CHANGELOG's markers. Full evidence belongs in immutable archives or proof files.
5. Aim for **5–8 KiB** here and **5–10 recent transitions** in CHANGELOG. UTF-8 byte gate: ≤12,288 PASS; 12,289–16,384 WARNING; >16,384 FAIL. Before an oversized update, run `python scripts/coordination_docs.py archive --dry-run`, then `archive` on a separate branch. See [maintenance instructions](docs/coordination-maintenance.md).
6. Never load entire historical archives, large JSON/SQL dumps or full Actions logs into Work context. Search an exact checkpoint ID and read bounded lines. Save reproducible work promptly; recover interrupted commits before new research.

## Current tracks and open release gates

- **Ask episode records LIVE:** shortest/longest/first/last completed episodes, UK/EN; C6 #50288800607 published; Worker/site release #50310385303 PASS.

- **Daily forecast tooltip LIVE:** integer daily counts and localized duration labels; raw values and longer-period means unchanged, #50310385303 PASS.

- **Ask LIVE** on locked Netlify 6b253cb9efd978af1b4d3d60. Multilingual questions, UK/EN answers, random examples with model-free exact matches, full-history weekday means, 23-city ranking and contextual city/metric/period prompts. In-memory context lasts 10 minutes with up to three follow-ups. Protected positive production dialogue/feedback, physical 90-day purge and next actual monthly update pending.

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

- Ask episode records: LIVE; positive human Turnstile retest and next routine C6 proof pending.

- Daily forecast tooltip: LIVE; monitor daily integer display and retain raw precision.

- Recheck Bing after recrawl. Monthly pin refreshed for 28 blobs in PR #300. Test new wording before widening support.

0. Verify next real C6 run with the new Sevastopol parser: all 23 receipts, writer/readback, Git-only publish and zero Netlify. 
1. Verify actual Netlify `c6-backup` scheduled invocation and, once both age gates permit, one owner-actor `c6_run_now` C2→Neon→Git-only publish. Production Netlify must remain locked; GitHub cron remains active but unreliable. Verify next physical 23-city C2→Git cycles after UI-race fix PR #221: writer, 21/21 continuity, reader, Git-only publication and zero Netlify. Data/non-UI drift blocks publication; collect anew next cycle or owner `c6_run_now`. Stabilization OPEN.
2. Monitor Active23 current-day rows after subsequent Git-only cycles, including URL rollover, 23-city parity, stale unclosed cap, clear behavior and trend; no regular Netlify deploys.
3. DST: no further activation/promotion. Preserve the source UTC fix and exact C2 canonical selector; in the next **scheduled** 23-city proof, verify the same eight witnesses and that three stale UIDs remain absent from calculations. Do not delete physical Neon evidence or enable the superseded research selector in PR #182.
4. UI/SEO: preserve 415-month archive, Ask runtime and monthly frontend pin; verify next physical monthly addition and no routine Netlify deployments.
5. Verify weekday split after next scheduled 23-city Git-only refresh; preserve release-manifest binding, zero Netlify auto-deploy and percentage denominators per weekday bar. Investigate Netlify-injected HTML strict byte-comparison smoke without redeploy.
6. Mark C6 stabilization CLOSED only after repeat-cycle proof; keep casualty/backfill separate.
7. Prepare encrypted independent PostgreSQL 18 logical backup, dedicated read-only role, owner-managed GitHub secret and offline-held encryption key; verify isolated restore and free-tier transfer/storage budget before activation. Keep live branch and both ancestors untouched.

## Latest accepted checkpoint — full text

<!-- coordination:history:start -->
## ASK-EPISODE-RECORDS-DAILY-FORECAST-LIVE-2026-12-18
- Owner GO; #50310385303 SUCCESS, proof #17230894808 SHA256 3e3e6db85106e08ea4c30920bd3b6044413b9fe59c2d592e5336398baa1402d0; site-prod@26b69066e7fac91068dc84d002b915202d1e0658, Netlify 6b253cb9efd978af1b4d3d60 READY/published/locked. C6 #50288800607 published 23-city records. 184 answers, 24 Ask browser cases, 28 chart cases, 56 assets/50 pages and UK/EN live smoke PASS; prior/new Worker protection, code readback, settings unchanged; monthly 28-blob pin simulation PASS. No Neon, source collection or schedule changes. Human positive Turnstile pending.

## ASK-EPISODE-RECORDS-C6-PUBLISHED-2026-12-18
- #50288800607 PASS; 23 cities, 37507 intervals, 13480 days, 461 months; artifact #17225985890; site-prod@d5517f57 Git-only, zero Netlify. Worker/UI pending.

## ASK-EPISODE-RECORDS-C6-MERGED-2026-12-18
- Owner GO; #310 merged `2eefd29a`; main docs CI #50276721529 PASS. Actual C6 pending; Worker/Netlify unchanged.

## ASK-EPISODE-RECORDS-RELEASE-PREFLIGHT-2026-12-18
- PR #310 `db48fc25`, #50262617622 PASS, proof #17211317363; actual 23-city repeat and fail-closed data isolation, five binding tests. Release preflight `b9487e0b` #50263562652 PASS, artifact #17211033544 SHA256 7686092edc592f9e6959e82bf988d9d479bcd45c3c3fe2df3316d44dd635e59b; 5/1007 changed/unchanged, 184 answers, 24 browsers, 284 regressions, 46-page monthly simulation. C6 explicit approval pending; no live changes.

## ASK-EPISODE-RECORDS-PREVIEW-2026-12-18
- PR #308 `4fdd425d`, #50259915905 SUCCESS, actual proof #17210865023 SHA256 596456b0dd25f81ab9e4a816b7cc96387ffa78d844f27f9d90524c3153891366. C6 #50232528363 readback #17200045992, site-prod@b7cef78c: 23 cities, 37,457 intervals, 37,367 complete-day starts; 184 actual answers, 24 mocked-security Chromium cases, 284 prior records PASS. WIP@9c2b67f8 #50260216468 Pages deployed, 8/8 live bytes and test Worker readback PASS; final negative HTTP non-JSON parse FAILED, proof #17210352822. Browser shows actual Dec18 generation; positive manual Turnstile pending. Candidate reader not active; no production mutation.

## UI-DAILY-FORECAST-TOOLTIP-TEST-PASS-2026-12-17
- Candidate `fix/daily-forecast-tooltip-20261217@a6b0c96e`, Actions #50091275052 SUCCESS; proof #17134460706 SHA256 2802556f20c6a9d327c3d94235eec274c323fabb6d5c44ce1026f5ff0e41fc06. 20 Node tests + completion-model regression, 28 actual Chromium chart cases (UK desktop/EN mobile; Kyiv/Kharkiv, including open-alert cap) PASS. Daily labels/counts rounded for display only, raw series and non-daily tooltip exact parity. First #50090677359 failed on missing generated English route; test-only bilingual build corrected. No site-prod, Netlify, Neon, data or scheduled changes by this track. Owner GO required for production release.

## ASK-EXAMPLES-LIVE-2026-12-16
- Owner GO. 33370ab7 #49819635801 PASS, proof #17008444506 SHA256 60cdb9061c49cb1f9e2beaaa6cfabdec68137ec62ab5a5790006a20a6ebbb59d. Production Worker only. Exact UK/EN examples use validated plans after rate and challenge checks, journal retained. Expanded 23-city rank recognition. 20 simulated UI submissions, four edited ranks, protection before/after, code readback and settings checks PASS. Positive human retest pending. Netlify, data and monthly pin unchanged.

## ASK-HYBRID-LIVE-2026-12-16
- Owner GO. site-prod@61ff2931, #49803187630 published, #49804128802 PASS, Netlify 6b228df0d752650278727dc5 READY+locked. Records, guarded day/month calculations and UK/EN SEO. Proof #17003392519 SHA256 3dd254feffcffad932570b37423caee08cee3b4f40f60cab5e238eb5028927ed.


<!-- coordination:history:end -->

## Evidence and documentation maintenance

- [Complete archive index and integrity](docs/coordination-archive/README.md): exact previous roots, original large historical blobs and dated snapshots; [machine manifest](docs/coordination-archive/manifest.json).
- [Maintenance contract and CLI](docs/coordination-maintenance.md). CI verifies byte limits, exact historical record coverage and immutable archives. Automatic archival proposes a PR only; no direct main push or auto-merge.
- **DOC-AUTO-MAINTENANCE-MERGE-02:** [PR #34](https://github.com/olegbalakin-cmyk/kyiv-air-alerts-grafana/pull/34) merged at `main@3735f359d2bfa3310cc7f9fd46f9c8f3a2af0e8f`; [Actions 41202336197](https://github.com/olegbalakin-cmyk/kyiv-air-alerts-grafana/actions/runs/41202336197) SUCCESS on main (unit tests, byte gate, archive integrity and dry-run). Roots: PROJECT_STATE **7,990 B**, CHANGELOG **7,127 B** at merge; 10 records / 8 unique checkpoint IDs archived with hashes. Main-only PR-proposal job is now active but no over-threshold PR-creation attempt yet; bot permission remains unproven. No required status checks/rulesets; protection unchanged. CLI/patch fallback remains available. This documentation checkpoint is not a Neon release.
