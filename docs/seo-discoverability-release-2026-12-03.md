# SEO discoverability — December 2026 draft

Owner requested release preparation only, no Netlify deployments until credits renew.

## Scope
- Both languages, all verified full months, 23 city/district series: search-specific titles, visible factual answer and matching meta description; city landing pages contain a linked monthly table across years.
- Monthly detail pages also include static previous-calendar-month and same-calendar-month-last-year comparisons for alert starts and actual time under alert, in both languages. Show the comparator's totals and signed absolute/percentage change from that comparator; only verified full months of the same series may be linked or compared. Missing periods are explicitly unavailable, zero baselines have no percentage, and monthly totals are not adjusted for month length. This does not change archive-refresh automation.
- Preserve city/district scope, verified coverage, actual time under alert, start counts, canonical/hreflang, sitemap URL inventory, provenance and source generation. No change to calculation, source collectors, Neon, casualty track, publication schedules or existing Netlify deployment.
- Keep the existing guarded Netlify production workflow. Regenerate from the latest verified same-generation dashboard at owner-approved release time. Review overlap with the separate late-month KPI fix before choosing release composition.

## Pre-release
- Offline QA: exact head, existing full-history contract + every bilingual city/month row/answer, same-generation verified source and offline build. No Netlify preview.
- Verify latest site-prod, independently check proof, review changes only, and obtain owner GO after credits renew.
- Use the existing locked one-shot publishing path; verify published HTML (Kyiv August 2026, Odesa August 2026, city tables, both languages), sitemap, canonical/hreflang and lock. Do not retry merely because Netlify injects HTML bytes.

## Search indexing (owner account access)
- Google Search Console: verify URL-prefix property https://ukraine-air-alerts.netlify.app/ if needed (HTML verification file/meta tag or supported method); submit sitemap.xml; inspect the exact UA and EN Kyiv August URLs, then representative city/month and district pages. Review index coverage, canonical selection and crawl errors; request indexing for a small representative set only.
- Bing Webmaster Tools: verify/import the property, submit sitemap.xml, inspect the same URLs and index coverage. No submission before the approved release.
- Record baseline and follow-up impressions, indexed pages and search query visibility. Meta's self-explanation is not proof of its search algorithm; no ranking guarantee.
- Do not use a search engine result as proof of absence from its index. Console inspection requires the verified property; availability of owner access has not been established.
