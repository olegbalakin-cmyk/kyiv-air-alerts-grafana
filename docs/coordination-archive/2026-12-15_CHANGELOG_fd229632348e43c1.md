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
### ASK-CORRECTIVE-PRODUCTION-LIVE-2026-12-15
- Owner GO; `site-prod@2e376fea`, #49550909169 PASS (real protected preview answered, separate EU production D1/Worker; no security bypass). #49551757984 SUCCESS; exact 1012-file build, Netlify `6b2141533b72e90484b5f91f` READY/published/locked; proof #16885162083 SHA256 `aa1f50dc1fac39caa7ddcd981dff3d9ebe3a9238308ced4fc5f940be8f6dca9b`. Restored 415 months/984 sitemap URLs, 56 asset witnesses/50 pages, 10-step tour UA/EN live PASS. Monthly 28-blob repin and full simulated 46-page addition #49551302321 PASS; physical monthly publication, actual production positive query/feedback and purge pending. No C6/Neon/data changes; prior Worker retained.


### ASK-CORRECTIVE-CANDIDATE-PASS-2026-12-15 — candidate only
- `77f7245c`, #49548977457 PASS, artifact #16885015067 SHA256 `d2db2c60f962483d9f3c3061960796c9037a03352f56864a50527b086052c87f`: archive restored 415/46 bilingual November pages/984 sitemap URLs, 138 KPI cases, all 10 tour steps on 6 viewports, 705 Ask browser checks. Explicit no-build publisher. Real HUD read-only browser #49549364001 PASS, proof #16882584886. #49549106597: no protected retest or production D1; release HOLD, monthly pin and runtime integration pending. Netlify, site-prod, Neon unchanged.


### ASK-DIAGNOSTICS-PREVIEW-LIVE-2026-12-15 — research only
- #49542877686 SUCCESS: 1330 calculation, 113 journal/attempt, 705 browser, 1 real model exact owner query; native D1 and Worker PASS. Proof #16881710202; 3 live files, 1986 unchanged. Pre-inference attempt journal and failure codes on test Pages only; human retest pending, no production changes.


### ASK-CLEAR-ORDINAL-PREVIEW-LIVE-2026-12-15 — research only
- #49533743722 SUCCESS (1330 calculation, 57 journal, 9 real model, 445 mocked browser checks; 4 live files, 1985 unchanged). Independent ordinal guard prevents latest/penultimate substitution. Proof #16877691769. Existing preview Worker updated, D1 and cron preserved; production unchanged.


### ASK-SINGLE-CHALLENGE-PREVIEW-LIVE-2026-12-15 — research only
- Examples fill only; single explicit challenge per submit, no verification on editing, no concurrent duplicate requests. #49524260184 SUCCESS (349 mocked browser checks; 3 live files, 1986 unchanged), proof #16871450578. Actual retest pending; production and server unchanged.


### ASK-JOURNAL-NATIVE-PREVIEW-LIVE-2026-12-15 — research only
- #49519786548 verify PASS (57 SQLite, 18 native D1, 5 real-origin rejection, 289 mocked browser checks); proof #16869340362. Temporary proof Worker removed, daily 03:17 UTC purge configured, physical cron pending. #49520248361 Pages SUCCESS (6 exact live files, 1983 unchanged); longest-alert, notice and feedback live in test only. Owner real query pending; no Netlify/Neon/site-prod changes.


### ASK-D1-STORAGE-PASS-2026-12-15 — research only
- Owner updated D1 permission; HTTP200. Research@560baf1, #49518462038 SUCCESS: isolated EU test database created, 27 actual D1 REST checks; 90-day deletion and synthetic cleanup PASS, zero remaining rows. Proof #16868045958, SHA256 `3335a60f7464aee001d1dbcfa1fef0543a2def323c24cbc075927d5d9127bec3`. Native Worker binding, browser integration and scheduled purge pending. No production collection, Netlify or Neon changes.


### ASK-DATA-JOURNAL-OFFLINE-PASS-2026-12-15 — research only
- Owner approved private D1 journal, reported answers, failure categories, feedback, 90-day purge. #49517658624 PASS (53 SQLite checks, no real model calls), D1 permission check HTTP401. Longest-alert #49516127950 PASS (109 checks, 6 model cases), proof #16867037768. No production changes. Corrective release pending integration, permissions and owner GO.


**ASK-DATA-PRODUCTION-LIVE-POSTCHECK-OPEN-2026-12-15 — deployed; corrective release pending**
- Candidate #49503496836 PASS; site-prod@78840214, Netlify #49504067145 published/locked `6b21033a428d5f71e0b06fb2`, postcheck FAIL. #49504709610/#49505166257 prove new panel and archive regression (415→392), HUD/tour click conflict. No second deploy, C2 or Neon change.


### ASK-DATA-CURRENT-MONTH-PREVIEW-LIVE-2026-12-15 — research only
- Real baseline unsupported reproduced; current named month fixed and clipped to verified completed days. #49500908381 real model and Worker update PASS, #49501216643 Pages activation PASS (125 browser checks, 4 live-byte witnesses, 1985 unchanged). User positive retest pending. No production changes.

### ASK-DATA-PROTECTED-PREVIEW-2026-12-15 — research only
- Owner GO for protected runtime and clean release copy. #49405535536 SUCCESS, 105 mocked browser checks, 6 live byte witnesses; #49405290494 real browser negative Turnstile PASS. Real positive user question pending. Production copy gate mandatory; no Netlify/Neon/site-prod changes.

### ASK-DATA-KPI-TOUR-PREVIEW-2026-12-14 — research only
- Panel below KPI; 10-step UA/EN tour. #49403134553 SUCCESS (117 checks, 3 exact live-file witnesses, 1985 files unchanged); proof #16813437479 `c3d41dc96ddda85d5b8ed7f886c78233bca4587f51b1c92ccae3048808a3d24d`. Netlify/Neon/site-prod unchanged; live inference pending.

<!-- coordination:history:end -->
