# Project State — current coordination snapshot

**Date:** 2026-11-30. **Weekday split per-column percentages LIVE on locked Netlify; 23-city same-release PASS.** Historical Neon cutover `GLOBAL_CUTOVER=YES`; four-hour Git-only updates unchanged. `DST_EXTRA_CORRECTION=NOT_REQUIRED` (status label only; research selector remains disabled); live active-alert status uncertified. English/trend/SEO LIVE. C6 stabilization tracked separately.
Latest accepted transition: **UI-KPI-MONTH-TAIL-OFFLINE-PASS-2026-11-30-01**; previous **NEON-ARCHIVED-LEAVES-REMOVED-2026-11-28-01**. Historical details below.

## Working instructions

1. Read this root file and [CHANGELOG.md](CHANGELOG.md) before repository work. This file governs current coordination; newer accepted repository checkpoints govern older chat memory.
2. Verify the relevant immutable commits, actual Actions runs and proof artifacts before technical action. A successful research job does not prove production deployment or a release PASS.
3. Keep production, development/WIP, historical reference, backfill, casualty and Neon/persistence tracks separate. Do not overwrite another worker's commits, force-push shared branches, expose credentials or infer a production change from research.
4. Keep unresolved blockers, track status and next tasks **outside** the history markers below. Put detailed accepted checkpoints inside them, newest first; retain the latest checkpoint. Prepend brief accepted transitions inside CHANGELOG's markers. Full evidence belongs in immutable archives or proof files.
5. Aim for **5–8 KiB** here and **5–10 recent transitions** in CHANGELOG. UTF-8 byte gate: ≤12,288 PASS; 12,289–16,384 WARNING; >16,384 FAIL. Before an oversized update, run `python scripts/coordination_docs.py archive --dry-run`, then `archive` on a separate branch. See [maintenance instructions](docs/coordination-maintenance.md).
6. Never load entire historical archives, large JSON/SQL dumps or full Actions logs into Work context. Search an exact checkpoint ID and read bounded lines. Save reproducible work promptly; recover interrupted commits before new research.

## Current tracks and open release gates

- **Ask data:** manual Actions testing only; public integration OFF.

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
## ASK-DATA-PREVIEW-2026-12-14 — research only
- PR #276, Actions #49369913478 PASS; 30 browser checks, one real query, no deploy. Next: owner QA.

## UI-KPI-MONTH-TAIL-OFFLINE-PASS-2026-11-30-01 — DRAFT UI fix, not deployed
- Nov30: early November leaves daily28 before the month closes; valid history is rejected and KPIs blank. Draft PR #269 `0834ee26e145b4a3b43f5db015fcb2db1b4fceed` reconciles partial-month counts/seconds/mean; preserves older monthly coverage. Actions #46374648011 PASS (24 boundary tests, 276 UA/EN renderer cases, 23 cities); artifact #15355384030 SHA256 `11a2397db277a82313572c89501ff27478e23d8ea0b8e668ef1b6c86f86f5ae9` verified. Existing UI/release preflights #46374655946/#46374655932 PASS; release SKIPPED. No browser QA, production merge/deploy, data or Neon mutation. Next: review and release UI fix separately.

## NEON-ARCHIVED-LEAVES-REMOVED-2026-11-28-01 — capacity recovered, backup pending
- Owner manually removed six archived Neon leaves: br-small-wind-b5yah69o, br-quiet-tooth-b51ewryz, br-polished-haze-b5u6rpiz, br-icy-forest-b5mfyezq, br-quiet-hat-b5z5hdqu, br-misty-darkness-b5wkoiyk. Independent list_branches on green-cake-44216048 confirms 3 remaining: live br-bold-mode-b5rub8pq and ancestors br-young-feather-b5q19nli / br-wandering-sunset-b5835alw. Prior production reader #46123335756 targets live branch. Seven slots free under 10-branch limit. No production branch or pipeline change. Independent encrypted backup not yet configured; native snapshot rejected on non-root live branch.

## C6-SEVASTOPOL-BOUNDARY-ACTIVATED-2026-11-28-01 — code activated; physical proof pending
- Owner GO; incident #46151335220 blocked 22/23 on old boundary orphan 25036; C2 artifacts #15266786068 and #15254954934. PR #261 main@838222e54ee825478e9f9ff73c5da112e8f1295a exact reader pin, PR #260 site-prod@5bc03fd875fe762700424e2fed363ac0d9147da6 exact parser blob 22a0ca10664ec485db0780375ba4805c2296c674. Offline #46159874132 and #46159895861 SUCCESS (15 collector, 8 pins, 4 weekday); at most 3 extra history pages within 100-page cap; orphan veto, 23-city gate and freshness unchanged. No manual dispatch or Netlify deploy, no data changes in merge. Next physical C2/Neon/readback/Git-only cycle pending.

## DOC-DST-STATUS-CLARIFIED-2026-11-22-01 — documentation label only
- Clarified the current coordination status to `DST_EXTRA_CORRECTION=NOT_REQUIRED`: eight valid DST witnesses are already counted and three stale physical UIDs excluded, supported by readback Actions #43706909819 and proof artifact #14159523883. Superseded research selector PR #182 remains disabled/unmerged. No runtime flag rename, Neon mutation, C2 change, production publication, or Netlify deploy.

## UI-WEEKDAY-SPLIT-LIVE-LOCKED-2026-11-22-01 — release verified independently
- Owner GO; preview PR #226 exact HEAD `75662e5ec013a550d73620e54ca1beb0ede1020f`, Actions #45013730066 SUCCESS (14 Node, 374 23-city integration, 57 browser cases), artifact #14751022637. Production PR #229 squash `site-prod@84c62de09b7df2f6a17e3cb7231bb4d88cd951f6`, follow-up gate repair `49abd7a562ab3becd1df4827aa12d9505be6565d`; Actions #45018819545 built and published Netlify `6b02d5edba0ff97b80b83052` READY/locked but overall FAILURE only on byte-comparing HTML modified by Netlify. Independent read-only Actions #45018970389 SUCCESS: exact served five JS/CSS assets, UA/EN HTML markers, 23-city same-release data and production lock PASS. UI fix LIVE, no duplicate redeploy; C2/Neon and regular Git-only publisher unchanged.

## C6-WATCHDOG-RUNTIME-OBSERVED-2026-11-22-01 — hourly invocations proven, fallback unproven
- Audit #45018145331 SUCCESS: 7 Netlify checks 04:47–10:47 UTC Nov22. After activation 09:47/10:47 C6_ATTEMPT_RECENT/no redundant dispatch; before activation 04:47–06:47 DRY_RUN_ONLY. Native C6 #44995863969 SUCCESS. Backup-triggered C6 NOT observed; C6_SCHEDULE_RELIABILITY=OPEN.

<!-- coordination:history:end -->

## Evidence and documentation maintenance

- [Complete archive index and integrity](docs/coordination-archive/README.md): exact previous roots, original large historical blobs and dated snapshots; [machine manifest](docs/coordination-archive/manifest.json).
- [Maintenance contract and CLI](docs/coordination-maintenance.md). CI verifies byte limits, exact historical record coverage and immutable archives. Automatic archival proposes a PR only; no direct main push or auto-merge.
- **DOC-AUTO-MAINTENANCE-MERGE-02:** [PR #34](https://github.com/olegbalakin-cmyk/kyiv-air-alerts-grafana/pull/34) merged at `main@3735f359d2bfa3310cc7f9fd46f9c8f3a2af0e8f`; [Actions 41202336197](https://github.com/olegbalakin-cmyk/kyiv-air-alerts-grafana/actions/runs/41202336197) SUCCESS on main (unit tests, byte gate, archive integrity and dry-run). Roots: PROJECT_STATE **7,990 B**, CHANGELOG **7,127 B** at merge; 10 records / 8 unique checkpoint IDs archived with hashes. Main-only PR-proposal job is now active but no over-threshold PR-creation attempt yet; bot permission remains unproven. No required status checks/rulesets; protection unchanged. CLI/patch fallback remains available. This documentation checkpoint is not a Neon release.
