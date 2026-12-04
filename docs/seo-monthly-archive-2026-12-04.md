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
