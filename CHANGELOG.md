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
### UI-DAILY-FORECAST-TOOLTIP-TEST-PASS-2026-12-17
- Candidate `fix/daily-forecast-tooltip-20261217@a6b0c96e`, Actions #50091275052 SUCCESS; proof #17134460706 SHA256 2802556f20c6a9d327c3d94235eec274c323fabb6d5c44ce1026f5ff0e41fc06. 20 Node tests + completion-model regression, 28 actual Chromium chart cases (UK desktop/EN mobile; Kyiv/Kharkiv, including open-alert cap) PASS. Daily labels/counts rounded for display only, raw series and non-daily tooltip exact parity. First #50090677359 failed on missing generated English route; test-only bilingual build corrected. No site-prod, Netlify, Neon, data or scheduled changes by this track. Owner GO required for production release.

### ASK-EXAMPLES-LIVE-2026-12-16
- Owner GO. 33370ab7 #49819635801 PASS, proof #17008444506 SHA256 60cdb9061c49cb1f9e2beaaa6cfabdec68137ec62ab5a5790006a20a6ebbb59d. Production Worker only. Exact UK/EN examples use validated plans after rate and challenge checks, journal retained. Expanded 23-city rank recognition. 20 simulated UI submissions, four edited ranks, protection before/after, code readback and settings checks PASS. Positive human retest pending. Netlify, data and monthly pin unchanged.

### ASK-HYBRID-LIVE-2026-12-16
- Owner GO. site-prod@61ff2931, #49803187630 published, #49804128802 PASS, Netlify 6b228df0d752650278727dc5 READY+locked. Records, guarded day/month calculations and UK/EN SEO. Proof #17003392519 SHA256 3dd254feffcffad932570b37423caee08cee3b4f40f60cab5e238eb5028927ed. Candidate #49802605530. Six files changed, 1006 unchanged. First smoke caught missing multilingual hint. Follow-up restored it and repeated live checks. Worker code updated once. 284 record checks, 1225 browser checks and four mocked UK/EN views passed. 130 research cases are separate from live tests. Monthly simulation passed. Protected positive retest and Bing recrawl pending.


### ASK-RECORDS-SEO-PREVIEW-2026-12-16 — preview only
- WIP@3af7c541, #49775535683 SUCCESS, proof #16986928021 SHA256 567161c9779ff67dad084410f4f0f39de7e9b3a2f840601d57eaaab5ef78570b. Full calendar day/week/month/year records, tied extrema, bilingual metadata, accessible logo heading and WebSite/Dataset JSON-LD. 284 metric comparisons, UK/EN desktop/mobile using mocked inference, six live byte checks PASS. 1983 files unchanged. Preview Worker only. Production UTF-8 headers and OG titles verified.

### ASK-CONTEXT-PRODUCTION-LIVE-2026-12-15
- Owner GO. site-prod@988c0305 from fd48ff97, #49653919481 SUCCESS, proof #16933831803 SHA256 fc7cd69b0f06518a116d068d307c7bae1ff133e77ca2a5269090334f556789fa. Netlify 6b21b429d59c4567d5c88af6 published READY and locked. Five files changed, 1007 unchanged. 56 asset and 50 page checks, UK/EN browser and tour PASS. Verified preview #16932780223, 6 model cases, 1225 mocked browser checks. Production Worker promoted, nullable D1 diagnostic columns verified, bindings and cron unchanged. 28-blob monthly pin and simulation PASS. No Neon or data changes.

### ASK-CONTEXT-CLARIFICATION-PREVIEW-LIVE-2026-12-15 — research only
- Candidate `fix/ask-context-clarification-20261215@6c042318`, #49649886992 verify SUCCESS; proof #16932780223 SHA256 `9c481076f7ef6fc81b7cfbf5ff64e0bb4dbfe8bb8bdb541c5d80ef41c64f9d80`. 92 context + 578 weekday + 1330 ordinal + 152 multilingual + 120 SQLite + 1225 browser checks PASS; 6 real synthetic model cases PASS (free quota gate). Test Worker + isolated D1 additive nullable diagnostic field updated; prior 90-day retention, Turnstile/rate gates unchanged. Branch Pages job denied before steps; exact tested Pages artifact #16932730276 republished via WIP@738737b3 #49650381984 SUCCESS, five live SHA witnesses, 1984 other files preserved; randomized examples and full-history weekday fix included. No production, Netlify, Neon, C6 or site-prod mutation by this track. User human positive retest pending; no production promotion without separate GO.


### ASK-MULTILINGUAL-PRODUCTION-LIVE-2026-12-15
- Owner GO; `site-prod@49aa657f`, #49557935552 SUCCESS, artifact #16886469920 SHA256 `421118d86d409ef3f225c4d3a014f6d99d8ac542b839569de73ac4581b865451`. One locked READY Netlify deploy `6b2148e295f518fca04df7a4`, 5 changed/1007 unchanged files, 56 asset/50 page witnesses, UA/EN live tour PASS. Prior #49556643851/#49557252001 stopped on CORS test instrumentation (not protection); Worker restored both times, no deploy. Synchronous actual browser protection PASS before/after code-only Worker promotion. 14 real model cases across 8 languages, 837 browser checks and monthly 46-page simulation retained with exact candidate hashes. D1/bindings/cron/Neon/data unchanged; positive human multilingual production query/feedback and physical purge/monthly run pending.


<!-- coordination:history:end -->
