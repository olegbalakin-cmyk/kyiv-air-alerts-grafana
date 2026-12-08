# Changelog — recent accepted transitions

Newest first. [Current state](PROJECT_STATE.md); [verified archive](docs/coordination-archive/README.md); [archive CLI](docs/coordination-maintenance.md). Retain 5–10 transitions, limit 12 KiB.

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
### SEO-MONTHLY-AUTO-ACTIVATED-2026-12-08-01 — enabled
- #274, #48036201885 PASS; live November already complete, zero deploy. First real new month pending. [Proof](docs/seo-monthly-archive-activation-2026-12-08.md).

### UI-DEC8-AUDIT-PASS-01
- #48021238226 PASS.

### UI-DEC8-PUBLISHED-LOCKED-01
- #275 live/locked; HTML audit pending.

### UI-DEC8-MERGED-01
- #275 merged; release pending; [proof](docs/dec8-release-qa.md).

### UI-DEC8-COMBINED-QA-PASS-01
- #275, #48018548819 PASS; [proof](docs/dec8-release-qa.md). Not live.

### C6-KYIV-PRECISION-LIVE-2026-12-02-01 — live
- #271, Actions #46928611222: 230 refinements, +3 new, 23 cities, zero Netlify; [proof](docs/kyiv-267-live.md). Repeat-cycle and independent backup pending.

<!-- coordination:history:end -->
