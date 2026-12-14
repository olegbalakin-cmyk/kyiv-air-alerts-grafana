# Project State — current coordination snapshot

**Date:** 2026-11-30. **Weekday split per-column percentages LIVE on locked Netlify; 23-city same-release PASS.** Historical Neon cutover `GLOBAL_CUTOVER=YES`; four-hour Git-only updates unchanged. `DST_EXTRA_CORRECTION=NOT_REQUIRED` (status label only; research selector remains disabled); live active-alert status uncertified. English/trend/SEO LIVE. C6 stabilization tracked separately.
Latest accepted research transition: **ASK-DATA-PROTECTED-PREVIEW-2026-12-15**. Production snapshot above remains the prior recorded state; this research checkpoint does not change it.

## Working instructions

1. Read this root file and [CHANGELOG.md](CHANGELOG.md) before repository work. This file governs current coordination; newer accepted repository checkpoints govern older chat memory.
2. Verify the relevant immutable commits, actual Actions runs and proof artifacts before technical action. A successful research job does not prove production deployment or a release PASS.
3. Keep production, development/WIP, historical reference, backfill, casualty and Neon/persistence tracks separate. Do not overwrite another worker's commits, force-push shared branches, expose credentials or infer a production change from research.
4. Keep unresolved blockers, track status and next tasks **outside** the history markers below. Put detailed accepted checkpoints inside them, newest first; retain the latest checkpoint. Prepend brief accepted transitions inside CHANGELOG's markers. Full evidence belongs in immutable archives or proof files.
5. Aim for **5–8 KiB** here and **5–10 recent transitions** in CHANGELOG. UTF-8 byte gate: ≤12,288 PASS; 12,289–16,384 WARNING; >16,384 FAIL. Before an oversized update, run `python scripts/coordination_docs.py archive --dry-run`, then `archive` on a separate branch. See [maintenance instructions](docs/coordination-maintenance.md).
6. Never load entire historical archives, large JSON/SQL dumps or full Actions logs into Work context. Search an exact checkpoint ID and read bounded lines. Save reproducible work promptly; recover interrupted commits before new research.

## Current tracks and open release gates

- **Ask data:** protected live-question UI on GitHub Pages (#49405535536); 105 mocked browser checks, real Turnstile rejection PASS. Next: owner genuine new question; release copy gate and separate production GO. Netlify integration OFF.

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
## ASK-DATA-PROTECTED-PREVIEW-2026-12-15 — research; real human question pending
- Owner approved below-KPI design and requested removal of disconnected-AI/test copy before release. WIP@d4d4acab, #49405535536 SUCCESS (105 mocked browser checks, 6 exact live-byte witnesses, 1982 unchanged Pages files), proof #16814284348 `15a70f2053cc25391dd3a6ef1ce24735291a7ea00dd24652f15af6cf28ef23df`. Isolated Worker/real managed Turnstile configured; #49404543060 had 25 offline checks PASS but direct HTTP failed (Cloudflare 1010); #49405290494 actual allowed-browser missing/invalid token rejection PASS, proof #16813783235. No real inference in automated preview tests. GitHub Pages live-question UI, frozen Dec14 data; owner must verify a genuine new question through Turnstile before production. Mandatory `release_gate.py --production` rejects all disconnected/test messages, mock keys, preview banner, stale fixtures and preview endpoint; use current validated Git data. No Netlify/Neon/site-prod changes or paid-plan upgrade.

## ASK-DATA-KPI-TOUR-PREVIEW-2026-12-14 — research only
- Owner-requested move below KPI; bilingual tour step, existing seen flag retained. WIP@bc0a56e, #49403134553 SUCCESS: 117 browser checks, 10 tour steps, 3 changed files live byte PASS, 1985 unchanged. Proof #16813437479. Next: owner QA, protected runtime. No production changes.

## ASK-DATA-INLINE-PREVIEW-LIVE-2026-12-14 — research only
- Owner requested inline dashboard panel, not separate page. Test #49399598289 failed compact-height assertion; corrected CSS in multicity-wip@8be921ba884fb0195bfca61d570c61b78b079e63. #49401931561 SUCCESS, 77 Chromium checks (UA/EN desktop/mobile), 146px desktop and 264px UA mobile collapsed; browser proof #16814010743 SHA256 `9091c18ac33e122cb7733861bc0786f3e903d92e39d8111e1bfcbafdc40b83c8`. Both `/review-ask-2026-12-14/` and `/review-ask-2026-12-14/en/` HTTP PASS. All 1,019 prior Pages files byte-identical. Frozen Dec14 site snapshot, 60 recorded plans, no live inference. Next owner inline design QA, then protected free-tier runtime. Netlify, Neon and site-prod not modified by preview.

## ASK-DATA-PAGES-PREVIEW-LIVE-2026-12-14 — research preview only
- Owner GO for GitHub Pages; integrated site design #49384494988 PASS (103 browser, 515 renderer, 108 data/calendar), artifact #16806496311 `da7ed532d23d7785d5b4105edf1970f827fd756fe84ec4dfc0c9eff7c8fd4e7c`. Publisher on allowed multicity-wip@e3e7de83, #49387601022 SUCCESS, both `/ask/` and `/en/ask/` HTTP PASS; preservation receipt #16806258248 `0aea7371a87d4f54a5d0d1cb200e313ff8189b0a71e284dcbcda381d2d0f4c05`. Reconstructed prior Dec4 review against 9 exact live/hash witnesses, retained 1,016 files. No change to Pages protection, Netlify, Neon, site-prod or C2/C6. Pages noindex, 60 recorded plans, no live inference. Next: owner design QA and separately protected free-tier Worker/Turnstile runtime gate.

## ASK-DATA-NATURAL-RENDERER-PASS-2026-12-14 — research; owner-confirmed first manual query
- Owner confirms accurate manual answer from #49377560046 (one real Gemma 4 call; artifact #16802193320 SHA-256 `956d712561ae6384059b9456693ac0d9182d0177c7a602716400068895d759c3`). Natural UA/EN formatting PR #276 `eb2030617334bbf6ed55566936d84a9d99f20a68`, #49378948385 PASS: 515 renderer, 62 browser, 98 data, 10 calendar checks; HTML artifact #16803541602 SHA-256 `023c3f04793372bea77f7dbf126754c8795f4f3b914a390c2aa989fbc958657c` verified. Corrected old October example to pinned dashboard 195h53m. One inference, calculations unchanged; Kyiv-local elapsed-time share handles DST, comparison denominator explicit, district scopes preserved. Repin owner-only manual workflow for human-language QA; new prose awaits owner review. No public runtime or deployment.

## ASK-DATA-PREVIEW-V2-PASS-2026-12-14 — owner accepts research UI
- PR #276 `cd6706783b7258f4c573a103aa15aca62ba6e36a`; Actions #49371963058 PASS: 56 Chromium checks, 98 data and 10 calendar assertions; artifact #16797944939 SHA-256 `520faeddbcc2341d07ab4db20ab0156d3bcebdbf0634e41ce8544ed256fda14f` verified. Lower manual result now independent and visible. Model proof #49368455852: 60/60 tuned cases; new-question smoke #49369913478 PASS. Workers Free owner-confirmed. Manual owner-only Actions via PR #277; first manual dispatch pending. No Worker deployment, Netlify, Neon, site-prod, C2/C6 changes. Next: owner tests unseen questions and reviews interpretation; then separate live preview runtime gate.

## ASK-DATA-PREVIEW-2026-12-14 — research only
- PR #276, Actions #49369913478 PASS; 30 browser checks, one real query, no deploy. Next: owner QA.

<!-- coordination:history:end -->

## Evidence and documentation maintenance

- [Complete archive index and integrity](docs/coordination-archive/README.md): exact previous roots, original large historical blobs and dated snapshots; [machine manifest](docs/coordination-archive/manifest.json).
- [Maintenance contract and CLI](docs/coordination-maintenance.md). CI verifies byte limits, exact historical record coverage and immutable archives. Automatic archival proposes a PR only; no direct main push or auto-merge.
- **DOC-AUTO-MAINTENANCE-MERGE-02:** [PR #34](https://github.com/olegbalakin-cmyk/kyiv-air-alerts-grafana/pull/34) merged at `main@3735f359d2bfa3310cc7f9fd46f9c8f3a2af0e8f`; [Actions 41202336197](https://github.com/olegbalakin-cmyk/kyiv-air-alerts-grafana/actions/runs/41202336197) SUCCESS on main (unit tests, byte gate, archive integrity and dry-run). Roots: PROJECT_STATE **7,990 B**, CHANGELOG **7,127 B** at merge; 10 records / 8 unique checkpoint IDs archived with hashes. Main-only PR-proposal job is now active but no over-threshold PR-creation attempt yet; bot permission remains unproven. No required status checks/rulesets; protection unchanged. CLI/patch fallback remains available. This documentation checkpoint is not a Neon release.
