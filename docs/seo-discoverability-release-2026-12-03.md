# SEO discoverability — December 2026 draft

Owner requested release preparation only, no Netlify deployments until credits renew.

## Scope
- Both languages, all verified full months, 23 city/district series: search-specific titles, visible factual answer and matching meta description; city landing pages contain a linked monthly table across years.
- Monthly detail pages also include static previous-calendar-month and same-calendar-month-last-year comparisons for alert starts and actual time under alert, in both languages. Show the comparator's totals and signed absolute/percentage change from that comparator; only verified full months of the same series may be linked or compared. Missing periods are explicitly unavailable, zero baselines have no percentage, and monthly totals are not adjusted for month length. This does not change archive-refresh automation.
- Open data: a shared UTF-8 monthly/daily CSV pair at `/stats/air-alerts-monthly.csv` and `/stats/air-alerts-daily.csv`, plus `/stats/open-data/` and `/en/stats/open-data/` landing pages, linked directly from every static archive page. CSV rows are derived only from the same verified full-month records as the HTML, with stable city keys, city/raion provenance, unrounded seconds, calendar timezone and snapshot timestamp. No invented rows, no raw episodes, no incomplete/unverified months. Add exactly two sitemap HTML routes; manifest records CSV row counts, byte lengths and SHA-256. Do not change chart CSV controls or archive-refresh scheduling; the separate archive automation must consume the same generator and include these CSV files/pages in its verified publication bundle.
- Preserve city/district scope, verified coverage, actual time under alert, start counts, canonical/hreflang, existing sitemap URL inventory plus the two open-data pages, provenance and source generation. No change to calculation, source collectors, Neon, casualty track, publication schedules or existing Netlify deployment.
- Keep the existing guarded Netlify production workflow. Regenerate from the latest verified same-generation dashboard at owner-approved release time. Review overlap with the separate late-month KPI fix before choosing release composition.

## Pre-release
- Offline QA: exact head, existing full-history contract + every bilingual city/month row/answer, same-generation verified source and offline build. No Netlify preview.
- Verify latest site-prod, independently check proof, review changes only, and obtain owner GO after credits renew.
- Use the existing locked one-shot publishing path; verify published HTML (Kyiv August 2026, Odesa August 2026, city tables, both languages), sitemap, canonical/hreflang and lock. Do not retry merely because Netlify injects HTML bytes.

## Search indexing (owner account access)
- Google verification: owner-provided HTML file is included byte-for-byte in the draft; both static build paths copy it to the production root. Verify its public URL after the separately approved Netlify deployment, then click Verify in Google Search Console. Preserve the file on subsequent builds. Do not verify or submit the test Pages URL. The production route-count gate includes the two new Open Data pages; the file-count gate includes the verification file. No deployment or change to monthly archive automation is authorized by this preparation.
- Google Search Console: verify URL-prefix property https://ukraine-air-alerts.netlify.app/ if needed (HTML verification file/meta tag or supported method); submit sitemap.xml; inspect the exact UA and EN Kyiv August URLs, then representative city/month and district pages. Review index coverage, canonical selection and crawl errors; request indexing for a small representative set only.
- Bing Webmaster Tools: verify/import the property, submit sitemap.xml, inspect the same URLs and index coverage. No submission before the approved release.
- Record baseline and follow-up impressions, indexed pages and search query visibility. Meta's self-explanation is not proof of its search algorithm; no ranking guarantee.
- Do not use a search engine result as proof of absence from its index. Console inspection requires the verified property; availability of owner access has not been established.
