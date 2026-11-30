# Owner-provided municipal snapshot — 2026-11-29 (OFF-only audit)

Refs #267 / #268. Read-only comparison, no production writes. The owner supplied `airalerts.json` and the public corrected URL:

https://data.kyivcity.gov.ua/dataset/statystyka-povitrianykh-tryvoh-u-misti-kyievi/resource/5e4fb8a8-f0c8-4a12-885f-192d1f0dba75/data/download

Independent HTTP fetch from this chat environment failed (cache miss); GitHub runner access to this corrected endpoint remains unproven. Do not confuse the uploaded snapshot with a successful runner HTTP acquisition. The raw owner attachment is not committed here.

## Input evidence
- Owner attachment: 917,638 bytes; SHA-256 `67e9036fa80d8abc34bf45907bc649eddd0102429fbbcdfa7c3f9143d79160ba`.
- 2,934 rows, all municipal AIR records for Kyiv CATUTTC UA80000000000093317; 2,934 unique UIDs and unique interval pairs; second precision, naive local ISO timestamps; zero nonpositive or overlapping local intervals. Coverage 2022-02-28 through 2026-11-23; three existing historical DST-ambiguous boundary witnesses held unchanged.
- Baseline pinned site-prod `87aee3c4e055654f72c59058ab4637b38673cd25`, alerts_combined.json blob `4df5a43f8390b5d4d33651a2a1f7d188890b7595`: 2,736 official_json + 229 kyiv_digital_live = 2,965. Baseline sum = 11,793,256 seconds, matching same-run active23_source_capture.json Kyiv count and sum. C6 #46302821430 writer, prepare and publisher jobs SUCCESS; preparation artifact 15327990381 and C2 archive 15327289566 exist; archive bytes not independently downloaded here.
- Existing historical 2,736 rows through Oct 26 exact cutoff have identical sorted local-boundary FNV-1a-64 fingerprint c3482d48d502151b in upload and baseline (noncryptographic consistency check, not proof of timezone fold or source identity).

## Reconciliation
- 198 newly available municipal rows after cutoff, 40 October starts and 158 November starts. Match by both local minute buckets, unique in both datasets, monotonically ordered; no unmatched row within the new snapshot coverage, no count change, no proposed new events. Preserve the 31 later minute-resolution rows, including Nov 29.
- 198 corresponding physical closed AIR Kyiv rows on live Neon were independently verified read-only: all both-minute-aligned, 514,200 seconds, sorted local boundary MD5 `1fdcffeb1a89e6b2d3d7383de0472557` identical to the 198 site-prod candidates. New exact duration sum 513,798 seconds; delta exact minus approximate = -402 seconds; absolute per-episode delta sum 4,068 seconds. 96 exact durations longer, 98 shorter, 4 equal. October start-month delta +190s; November start-month delta -592s (not calendar-day allocated totals). No DST ambiguity in the new 198 interval range.
- Candidate full baseline sum after replacement: 11,792,854 seconds; count stays 2,965. 2,934/2,965 exact-source rows (98.95%). These are source-level offline deltas, not a published correction or a complete canonical reader proof.
- The uploaded file does not contain Nov 29. Do not infer its seconds from the UI duration.

## Reproduction
Parse the upload's dateTimeStart/dateTimeEnd as Kyiv local civil timestamps, validate raw scope, IDs and fields; keep prior exact rows including their already selected UTC folds. Sort start/end pairs. Read the exact pinned alerts_combined.json. Check unique minute-floor pairs of both boundaries for each of the 198 newly available municipal records and compare ordering and interval neighborhoods; compare actual UTC elapsed seconds (no transition in this new range). Verify the corresponding Neon physical slice with a SELECT only, aggregating count, seconds and MD5 of newline-separated YYYY-MM-DDTHH:MM:SS|YYYY-MM-DDTHH:MM:SS local boundary pairs ordered by start/end. Do not use MD5 alone to authorize mutation.

## Remaining release gates
1. One bounded GitHub runner GET to the owner-provided corrected URL, validate HTTPS redirects, expected JSON schema/scope, SHA, IDs, freshness and actual cutoff. Never persist signed redirect URL or credentials.
2. Apply existing canonical selection/reader lineage; record reviewed one-to-one supersession mapping and source precision metadata. Verify isolated DB readback, all 23-city parity, no duplicates, no downgrade on fallback, rollback and backup readiness. Do not rewrite pre-cutoff history or change UTC fold selection.
3. Stage minimal endpoint fix and freshness check in isolated site-prod-derived development branch; preserve weekly exact reconciliation and minute fallback. Separate owner release GO before activation. No live Neon, production site-prod, workflow schedule, or Netlify changes.
