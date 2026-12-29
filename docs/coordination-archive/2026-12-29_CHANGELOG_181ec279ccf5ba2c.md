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
### C6-EXACT-RETRY-READER-MERGED-PHYSICAL-PENDING-2026-12-29
- Owner GO; #325 merged `main@0f5589d43b53f885db193d1ac354dfc45f6cef84`, offline #52501180412/#52501180231/#52501180261/#52501180291/#52501180350 PASS. Incident #52437358751 artifacts 18111510837/18111446181: 38,657 episodes already persisted, null run ID, reader discarded prior exact-corpus commit. Local 8 tests incl. actual C2 bundle with synthetic readback PASS. Pinned-reader compatibility resolves real committed same-branch/corpus cutoff; exact membership and mutation gates retained. Owner `c6_run_now` #52501489612 started; physical readback, publication and exact no-op repeat proof PENDING. Last verified Active23 #52427863568 03:48 Kyiv, 23 cities. No Netlify deploy or writer change.

### DAILY28-COMPARISON-LIVE-2026-12-24
- Owner GO. PR #318 site-prod@53dd1cd5b4a13061fd10f7cadf4c6a40f194daec. Release @0e1f4d41 #51612232950 PASS, proof 17778114007 SHA256 99ddc27c0b62f8d9b3336b9bd0df977759454a44bdd5c932093912410f567c72. Chrome UK/EN Kyiv, Dnipro, Lviv: zero + 28 dates, totals match daily chart. Only app.js and two HTML entries changed. Netlify 6b2d36b6811862f7a643440c ready/published/locked, 28 assets and 50 routes verified. No changes to archive data, C6, Worker or Neon.


### STATIC-ARCHIVE-HISTORICAL-REVISION-LIVE-2026-12-20
- Owner GO; #50612173540 SUCCESS, proof 17360770814; C6 #50584338815 site-prod@0d94a253. 23 exact witnesses, 15 corrected November city-months, 415 verified months, 984 unchanged URLs. 28 assets/96 live HTML PASS; Netlify 6b27aaeff8e95d66e7f2214c READY/published/locked; one deploy, no C6/Neon/Worker/schedule changes.

### HISTORICAL-GAP-REPAIR-LIVE-2026-12-18
- #50339076703 SUCCESS, 27 conflicts/15 cities, 652.544h removed; 21/21 continuity, 23 captures, Neon readback PASS, 37,556 intervals; Git-only `site-prod@0262988f`. Live November all-23 table, Uzhhorod 5/6h04m, Ternopil 27/31h53m, Chernivtsi 21/23h56m. Netlify locked, zero deploys, archive unchanged.

### HISTORICAL-GAP-REPAIR-MERGED-PUBLISH-PENDING-2026-12-18 — code merged, not live
- Owner GO; #314 main@32fd3c73 and #312 site-prod@b3e3fea8 merged; exact bridge pin verified, CI PASS. Routine C6 Git-only publication and live verification pending; no Netlify/static archive deploy.


### HISTORICAL-GAP-REPAIR-OFFLINE-PASS-2026-12-18 — DRAFT, not live
- #312 `306e3bc9` on site-prod; Dec4 #47411888953 / artifact 15884938314 and upstream Vadimkin@816173c4 prove wrong merged rows; Dec18 actual C2 #50288800607 / artifact 17224149370: 27 conflicts in 15 cities, 37,507→37,536 intervals, 652.545 excess hours. 11 tests, 23-city aggregation and Ask summary offline PASS. Full isolated pipeline/readback & owner GO pending; production, Neon, source and schedule unchanged.


### ASK-EPISODE-RECORDS-DAILY-FORECAST-LIVE-2026-12-18
- Owner GO; #50310385303 SUCCESS, proof #17230894808 SHA256 3e3e6db85106e08ea4c30920bd3b6044413b9fe59c2d592e5336398baa1402d0; site-prod@26b69066e7fac91068dc84d002b915202d1e0658, Netlify 6b253cb9efd978af1b4d3d60 READY/published/locked. C6 #50288800607 published 23-city records. 184 answers, 24 Ask browser cases, 28 chart cases, 56 assets/50 pages and UK/EN live smoke PASS; prior/new Worker protection, code readback, settings unchanged; monthly 28-blob pin simulation PASS. No Neon, source collection or schedule changes. Human positive Turnstile pending.

### ASK-EPISODE-RECORDS-C6-PUBLISHED-2026-12-18
- #50288800607 SUCCESS, `C6_EPISODE_RECORDS_PASS` (23 cities, 37507 intervals, 13480 days, 461 months); #17225985890; site-prod@d5517f57 Git-only, zero Netlify. Worker/site release pending.

### ASK-EPISODE-RECORDS-C6-MERGED-2026-12-18 — production release pending
- Explicit owner GO. #310 squash merged `main@2eefd29a735e4896b99ed839bebc5113f9ea1bcb`; #50276721529 docs CI PASS. Last C6 #50232528363 precedes merge; physical publication with new records not verified. Worker and Netlify unchanged; await actual normal C6, then one guarded release. No Neon, source or schedule changes.

### ASK-EPISODE-RECORDS-RELEASE-PREFLIGHT-2026-12-18 — not LIVE
- Owner reports test works; site GO. C6 integration PR #310 `db48fc25` #50262617622 PASS #17211317363. Exact production bundle preflight #50263562652 PASS #17211033544: 5 changed, 1007 unchanged, actual 23-city repeat/fail-closed, 184 answers, 24 browsers, 284 regression, 46-page monthly simulation. Separate C6 owner approval pending; no live mutation.

### ASK-EPISODE-RECORDS-PREVIEW-2026-12-18 — test only, protected smoke incomplete
- PR #308 `4fdd425d`, #50259915905 SUCCESS, proof #17210865023; actual C6 #50232528363/readback #17200045992, site-prod@b7cef78c; 23 cities, 37,457 intervals, 184 answers, 24 mocked-security Chromium, 284 regression checks PASS. WIP@9c2b67f8 #50260216468 deployed Pages and preview Worker, 8/8 live bytes PASS, proof #17210352822; final negative HTTP JSON parse failed, human Turnstile positive pending. Preview static Dec18 data, banner stale Dec14; generator candidate inactive. No production changes.
<!-- coordination:history:end -->
