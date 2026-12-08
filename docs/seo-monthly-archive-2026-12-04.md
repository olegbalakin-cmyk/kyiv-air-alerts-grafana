# Monthly static archive: December 2026 preparation

Scope: read-only candidate preparation; no Git publication, Neon access, Netlify credentials, or deploy.

## Why November is missing

The four-hour C6 publisher updates the dashboard JSON, not the standalone historical index or the HTML archive. The current source at site-prod f3f19f38d82a49a3f884db7964b71007ce11ae5d embeds a same-generation, 23-city historical KPI with 415 verified months (November for all 23), vs the previous 392. C6 run 47284035462 succeeded including physical readback and Git publication; preparation artifact 15818179526 digest sha256:26c0b26517aa9c95ef1002e92b63deac31bdf74fcb08067606d5723783d253f8. Current locked production deploy 6b02d5edba0ff97b80b83052 dates from Nov 22. PR #193 established the earlier monthly approach; #194 intentionally left scheduling OFF.

## Draft implementation

Use the existing same-generation verified Neon exporter and static archive builder from an exact site-prod checkout, not the stale standalone file. Validate the production authority / manifest binding, all day arrays, the previous local calendar month for all 23, and monthly dashboard parity. Read the actual published manifest AND its bound historical index; compare verified month identities. A completed month already present in all 23 is NO_CHANGE, regardless of timestamp changes; a missing/partial month or a coverage/scope regression blocks. Corrections to previous verified months are listed in the proof. A locally built candidate cannot authorize publication. The workflow retains a complete static bundle and verifies all 46 new localized pages and sitemap inclusion. No Netlify preview/deploy. Schedule is proposed for days 3–10 each month (08:23 UTC), allowing retry without a deploy; it remains dormant before default-main merge.

## Release and activation gates (not included as a live change)

- Review actual Actions proof, including current live baseline and full build. If the live baseline is inaccessible, the artifact is QA only.
- After credits return: combine with separately approved UI changes in the normal owner-gated one-shot production release. Re-export from the then-current site-prod generation, run frontend/browser QA, compare all 23 November pages in both languages and verify sitemap, manifest and exact new Netlify lock. No extra preview credit needed.
- Activate the read-only monthly preparation on main only after owner GO. A production auto-publisher is a separate release gate: use the existing one-shot locked publisher; default-OFF owner flag; serialize with all other releases without cancellation during unlock/relock; recheck current published baseline immediately before publish; refuse unexpected frontend drift; verify canonical live archive, index, 46 pages and lock. Do not retry a successful publication just because a post-smoke failed. Explicitly approve any verified historical revision policy before automatic promotion.
- Do not change four-hour C6, Neon, casualty, backfill, or historical selectors. No production publishing code is activated by this draft.


## Owner-approved activation, 2026-12-08

The December production release is already live and locked (6b17c12162032dc4df20ecc1; independent audit #48021238226, 15/15 assets and 50/50 HTML). November is already present for all 23, so the first real preparation must be NO_CHANGE with zero Netlify use.

The new workflow is scheduled on main at 08:23 UTC on days 3–10. All pushes/manual dispatches remain read-only. Only a first-attempt scheduled main run with the explicit owner-enabled flag and AUTO_READY may invoke the existing locked publisher. Publication is limited to exactly 23 additional verified city-months (46 localized pages) for the previous Kyiv calendar month; no earlier revisions, missing months, coverage regression, partial publication, stale source (>48h), or unapproved frontend drift. The frontend and publisher are pinned to the audited Dec8 release; repin after a separately approved UI release. Previous month is rechecked against dashboard seconds and all archive/CSV/sitemap tests. Fresh site-prod head, immutable actual published baseline and lock are rechecked immediately before one guarded release. Live verification checks 23 assets and 50 pages. Already complete month is NO_CHANGE, even after a successful publication with a later post-smoke failure, so no duplicate release. An uncertain or mismatching baseline blocks. If a scheduled run is blocked, the next day in the window can check again; no automatic recovery of historical revisions or multi-month catch-up.

The simulation uses the immutable Dec8 source with a hypothetical pre-November baseline. It has no credentials, is never allowed to publish, and proves the real candidate build/46-page parity. Production proof of the first new month remains pending until an actual scheduled READY run. Keep four-hour C6, Neon, casualty and backfill untouched.
