# Ask single episode extrema — isolated candidate (2026-12-17)

This is **not deployed**. No production, Netlify, Neon, source data, C6 schedule, or live Worker changes. The files are test copies. No accepted production checkpoint.

## Audit

- Coordination read: main a733a5167c8036877ee0542c485a0d523aa30b99. Current Ask release evidence: commit 33370ab7eb0a4d263987de839b8f811f86a3c184; Actions 49819635801 verify SUCCESS; artifact 17008444506 digest 60cdb9061c49cb1f9e2beaaa6cfabdec68137ec62ab5a5790006a20a6ebbb59d.
- Source pin: site-prod 8e91672877ad6150689fc29ccacc73da52a002df. Production Ask frontend core blob 9cffe1e74d8b52e922f77015c5304bfdefc17d86. It defines longest_alert but not shortest_alert, first_alert, or last_alert. A calendar day extreme is not an individual alert. The existing last_clear_day is a different question.
- The current producer build_time_of_day_heatmap.py emits average, percentiles and maximum, but not a minimum for individual completed intervals. A minimum cannot safely be recovered from averages/daily unions. The proposed additive producer schema must be separately reviewed and integrated into the canonical producer, C6 compatibility and release binding after owner approval. Do not copy the prototype into C6 or schedule it.
- Candidate: model-free bounded all-history shortest/longest interpretation with one explicit city after existing protection; explicit missing-data result, not a fictional value; shortest uses positive completed intervals and same-release source/coverage validation. Matching min ties are reported by month; boundary uncertainty is fail-closed. No explicit historical-range, first/last single-alert timestamp, live open-episode support. These need a verified episode-level data contract and independent review, not a guess.
- Worker prototype patches the exact prior proof artifact and preserves other Worker behavior; not deployed. Client prototype is a copy of the exact site-prod files with changes isolated in this directory.

## Evidence

Executed 65 assertions in a JavaScript isolate on original and candidate core/calendar source after removing module export/import syntax (synthetic data, eight language variants; minima/ties, zero/invalid duration, missing schema, mismatched source, partial boundary, longest object parity). See fixture-tests.mjs for repeatable Node version; no Chrome or Worker runtime proof yet. The local execution environment failed to provision, so full browser/Node/real-data and integration checks must be proven separately. 
