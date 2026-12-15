# Changelog — recent accepted transitions

Newest first; current coordination lives in [PROJECT_STATE.md](PROJECT_STATE.md). Full historical text, SHA/Actions/artifact references and exact previous roots are preserved in the [archive index](docs/coordination-archive/README.md), verified by its manifest. Maintain 5–10 brief transitions; use the [archival CLI](docs/coordination-maintenance.md) before growth exceeds 12 KiB.

**C6-WATCHDOG-RUNTIME-OBSERVED-2026-11-22-01 — actual checks verified; fallback pending**
- Actions #45018145331 SUCCESS: seven Netlify checks Nov22 04:47–10:47 UTC. After activation 09:47/10:47 C6_ATTEMPT_RECENT (correct skip); before activation 04:47–06:47 DRY_RUN_ONLY. Native C6 #44995863969 SUCCESS, no backup-triggered C6 yet. Schedule reliability still OPEN.

**C6-WATCHDOG-ENABLED-DEPLOYED-PROOF-PENDING-2026-11-22-01 — backup enabled; physical dispatch still pending**
- Owner PAT added as secret; `C6_BACKUP_ENABLED=true`; isolated Netlify deploy `6b02b299b68451c6ef022581` READY, cron :47 UTC hourly. Activation Actions #45006564410 SUCCESS. Production Netlify deploy unchanged; C6 #44995863969 updated site-prod@c60c5739. Runtime watchdog invocation and owner-actor catch-up dispatch NOT VERIFIED. `C6_SCHEDULE_RELIABILITY=OPEN`.

**C6-WATCHDOG-SEPARATE-DRYRUN-LIVE-2026-11-21-01 — separate Netlify scheduled watchdog deployed, dispatch still OFF**
- PR #224 main@500576ff; isolated Netlify project id 4370af81-4ccf-485c-8e43-5a9184ee7565, deploy 6b020ecee1511caa3ff3792d READY with function `c6-backup` cron :47 UTC hourly. Actions #44952344169 deploy SUCCESS, #44952250179 offline 13 Node + 3 owner-gate PASS. No secret vars or PAT, `C6_BACKUP_ENABLED` unset, hence no automatic C6 dispatch. Owner token, separate-site activation and actual fallback proof pending; no website Netlify/Neon/site-prod change. `C6_SCHEDULE_RELIABILITY=OPEN`.

**C6-CRON-RELIABILITY-AUDIT-2026-11-21-01 — observed missed/delayed four-hour starts; no scheduler change**
- Nov18–21: 9 scheduled C6 starts vs 24 nominal slots, while unrelated casualty/backfill workflows also delayed or missing. Same cron on main, no disabled workflow; no confirmed GitHub incident. Recorded bounded diagnosis in `docs/c6-scheduled-reliability-2026-11-21.md`; add independent freshness/attempt-gated recovery only with separate owner GO. `C6_SCHEDULE_RELIABILITY=OPEN`; zero live changes.

**C6-UI-RACE-RECOVERY-MAIN-OFFLINE-PASS-2026-11-21-01 — UI-only race recovery merged; real production cycle pending**
- Scheduled #44905215404 wrote to Neon but Git-only publish blocked after UI PR #219 advanced `site-prod` mid-run. PR #221 merged `main@8eba3cd7d4a50568b1ee399d155e6656b8a4c039`: revalidate and retry once across allowlisted UI-only changes; data/non-UI drift fail-closed (fresh C2 on next schedule or owner manual). Offline Actions #44950124198 PASS (8 new + 12 existing C6 tests), docs CI #44950124236 PASS. Zero Netlify, no immediate `site-prod`/Neon release; scheduled proof pending, stabilization OPEN.

**UI-ACTIVE23-URL-ROLLOVER-FIX-LIVE-2026-11-21-01 — saved full 28-day range follows scheduled refresh**
- C6 #44850889425 PASS; actual browser #44905182276 exposed old URL capped at Nov20, while #44905071873 showed Nov21 on clean URL. PR #219 site-prod@fcef2eb9, one-shot #44905428716 SUCCESS, proof #14707134897, Netlify `6b01928589f62e08bb7e4793` READY+locked. Live browser #44906316130 PASS for UK/EN/stale-URL Nov21. No C2/Neon/data changes; custom date filters unaffected.

**UI-ACTIVE23-LIVE-LOCKED-2026-11-20-01 — source-bound last-bar UI production READY+locked**
- Scheduled C6 #44778822214 SUCCESS, 23-city source sidecar on site-prod (6 open at capture), zero Netlify; UI PR #217 site-prod@60cb8bb, one-shot build fix@096504ba, Actions #44812658726 SUCCESS, proof #14667572246; Netlify `6b00af31d1f034384896af23` published READY+locked. 8h/local-midnight expiry, not a live status feed. Legacy automatic Netlify push disabled; C6 repeat-cycle stabilization OPEN.

**C6-ACTIVE23-SOURCE-REGISTERED-UI-PREVIEW-PASS-2026-11-20-01 — producer main, UI still gated**
- PR #213 merged main@`615e91244b9750cd9a1584ec3027537ad2255734`, physical 6-file release binding offline #44721997889 PASS. UI PR #214 still draft; Chromium [#44722499442](https://github.com/olegbalakin-cmyk/kyiv-air-alerts-grafana/actions/runs/44722499442) SUCCESS 27/27 cases, screenshot/JSON proof #14623105687, archived Netlify preview only. First actual scheduled C6 source-sidecar publication still UNVERIFIED; production Netlify and site-prod unchanged. No claim of live rollout.

**UI-ACTIVE23-LIVE-SOURCE-OFFLINE-PASS-2026-11-20-01 — source-bound release preparation, DRAFT ONLY**
- Producer C6 PR #213 and UI PR #214 UNMERGED. C2 source→physical 6-JSON release SHA/clock binding offline Actions #44721997889 PASS; 23-city UI expiry/clear/count regression #44721447216 PASS. Browser QA and real scheduled Git-only proof remain release gates. Prod Netlify site locked; no data, C2 or Netlify publication.

**UI-ACTIVE23-BROWSER-RENDER-PASS-2026-11-20-01 — Nov20 actual Chart.js rendering PASS on unpublished draft**
- Chromium regression #44702699636 FAIL showed Nov19, missing snapshot and `site-derived.json` 404 despite static source PASS. PR #208 HEAD `3101a468` isolates complete Netlify draft bundle, Actions [#44703989283](https://github.com/olegbalakin-cmyk/kyiv-air-alerts-grafana/actions/runs/44703989283) SUCCESS: 27 browser cases, 23 cities, UA desktop/EN mobile, actual Nov20 axis tick/bar, trend on/off; proof artifact #14614097420 (screenshots/JSON), Netlify draft `6b0007017cdb6d8c97bdbc05` READY/unpublished. Production unchanged; frozen source is not live publisher.

<!-- coordination:history:start -->
### ASK-DATA-PROTECTED-PREVIEW-2026-12-15 — research only
- Owner GO for protected runtime and clean release copy. #49405535536 SUCCESS, 105 mocked browser checks, 6 live byte witnesses; #49405290494 real browser negative Turnstile PASS. Real positive user question pending. Production copy gate mandatory; no Netlify/Neon/site-prod changes.

### ASK-DATA-KPI-TOUR-PREVIEW-2026-12-14 — research only
- Panel below KPI; 10-step UA/EN tour. #49403134553 SUCCESS (117 checks, 3 exact live-file witnesses, 1985 files unchanged); proof #16813437479 `c3d41dc96ddda85d5b8ed7f886c78233bca4587f51b1c92ccae3048808a3d24d`. Netlify/Neon/site-prod unchanged; live inference pending.

### ASK-DATA-INLINE-PREVIEW-LIVE-2026-12-14 — research only
- Owner-requested inline dashboard panel; #49401931561 SUCCESS (77 Chromium checks, 146px desktop/264px UA mobile); both bilingual preview routes HTTP PASS. All 1,019 prior Pages files unchanged. Saved examples only. No Netlify/Neon/site-prod changes. Next: design QA and protected runtime.

### ASK-DATA-PAGES-PREVIEW-LIVE-2026-12-14 — research only
- Owner GO; #49384494988 PASS (103 browser checks); #49387601022 SUCCESS, `/ask/` and `/en/ask/` served on GitHub Pages. Prior Dec4 review retained; no Netlify/Neon/site-prod changes. Saved examples only; protected live runtime pending.

### ASK-DATA-NATURAL-RENDERER-PASS-2026-12-14 — research only
- Owner manual #49377560046 accurate; natural UA/EN renderer #49378948385 PASS (515 renderer, 62 browser, 98 data, 10 calendar). One inference unchanged. Repin owner-only testing, owner prose review pending; no deployment.

### ASK-DATA-PREVIEW-V2-PASS-2026-12-14 — owner accepts research UI
- PR #276 `cd670678`; #49371963058 PASS (56 browser, 98 data, 10 calendar); artifact #16797944939 verified. Owner-only manual Actions via #277, first manual dispatch pending. No public deployment. Next: novel questions and isolated runtime QA.

### ASK-DATA-PREVIEW-2026-12-14 — research only
- PR #276, #49369913478 PASS: offline HTML (30 browser checks), one real query; owner-only manual workflow. No Netlify/Neon/site-prod changes. Public integration OFF.

### UI-KPI-MONTH-TAIL-OFFLINE-PASS-2026-11-30-01 — late-month KPI fix, DRAFT only
- PR #269 HEAD `0834ee26e145b4a3b43f5db015fcb2db1b4fceed`; Actions #46374648011 PASS (24 boundary tests, 276 UA/EN renderer cases, 23 cities), artifact #15355384030 hash verified. Partial-month prefix reconciled against monthly count/time/mean; older monthly coverage preserved. UI/release preflights PASS, release skipped. No browser QA or production publication; next task is UI review/release.

### NEON-ARCHIVED-LEAVES-REMOVED-2026-11-28-01 — six archived leaves removed by owner
- Owner manually removed six archived Neon leaves: br-small-wind-b5yah69o, br-quiet-tooth-b51ewryz, br-polished-haze-b5u6rpiz, br-icy-forest-b5mfyezq, br-quiet-hat-b5z5hdqu, br-misty-darkness-b5wkoiyk. Independent list_branches on green-cake-44216048 confirms 3 remaining: live br-bold-mode-b5rub8pq and ancestors br-young-feather-b5q19nli / br-wandering-sunset-b5835alw. Prior production reader #46123335756 targets live branch. Seven slots free under 10-branch limit. No production branch or pipeline change. Independent encrypted backup not yet configured; native snapshot rejected on non-root live branch.

### C6-SEVASTOPOL-BOUNDARY-ACTIVATED-2026-11-28-01 — code activated, physical proof pending
- Owner GO; incident #46151335220 blocked 22/23 on old boundary orphan 25036; C2 artifacts #15266786068 and #15254954934. PR #261 main@838222e54ee825478e9f9ff73c5da112e8f1295a exact reader pin, PR #260 site-prod@5bc03fd875fe762700424e2fed363ac0d9147da6 exact parser blob 22a0ca10664ec485db0780375ba4805c2296c674. Offline #46159874132 and #46159895861 SUCCESS (15 collector, 8 pins, 4 weekday); at most 3 extra history pages within 100-page cap; orphan veto, 23-city gate and freshness unchanged. No manual dispatch or Netlify deploy, no data changes in merge. Next physical C2/Neon/readback/Git-only cycle pending.

### DOC-DST-STATUS-CLARIFIED-2026-11-22-01 — extra correction not required
- Documentation-only clarification: replace ambiguous `DST_CORRECTION=OFF` *status label* in current state with `DST_EXTRA_CORRECTION=NOT_REQUIRED`. Actions #43706909819 SUCCESS and proof artifact #14159523883 confirm eight valid witnesses and three excluded stale UIDs. Research PR #182 remains unmerged/disabled; no environment flag, C2, Neon, Netlify or production data changes.

<!-- coordination:history:end -->
