# Official history gap repair — 2026-12-18 (offline only)

## Evidence
- Actual bad writer/C6: [#47411888953](https://github.com/olegbalakin-cmyk/kyiv-air-alerts-grafana/actions/runs/47411888953), published site-prod@78da08ee9115f3d1053e1382d73184ce1653b7a8. C6 evidence artifact 15884938314; raw original UkraineAlarm page captured in historical_source_receipts.json. Neon canonical run 833f78f8-d1e0-42c6-b46e-e3474ae29689. 18 DB witnesses in 13 cities.
- Upstream Vadimkin resumed current exports on Dec 4. [Pinned CSV 816173c4](https://github.com/Vadimkin/ukrainian-air-raid-sirens-dataset/blob/816173c461be60cddbfdeb8ffd3edb7d1a22bb3d/datasets/official_data_uk.csv) contains all 27 November conflicting rows at matching bounds. Source uses whole-second timestamps. The historical producer accepted these alongside newer same-region UkraineAlarm records; interval union filled gaps that the official history does not cover. Why the upstream exporter generated the bad rows remains unverified.
- Actual later C2 #50288800607 artifact 17224149370, C6 proof 17225985890, published site-prod@d5517f57. Complete bridge JSON from that exact publication: 11,278 AIR events. All 23 city payloads, 37,507 intervals. Comparison confirmed 27 November conflicts in 15 cities; 8 cities unchanged. 29 restored starts; 652.545 fewer historical hours across the city-months. A September 16 boundary case is intentionally excluded at the immutable static bridge seam. Three other long post-seam intervals appear as long rows in UkraineAlarm itself; separate source-quality review, not this upstream-gap defect.

## Candidate
Use exact same-city continuous official API completed AIR episodes when a lower-priority historical row covers two or more disjoint official events with both outside boundaries within two seconds. Remove only the historical gap-filling row before the regular UTC union; keep official rows. Never alter raw source snapshots or physical Neon evidence. Preserve static seam, disjoint rows, genuine official long episodes, source fetch/schedule. Unsupported long historical rows (>24h with >1h uncovered inside continuous official history) fail closed for review.

## Offline results
- 11 unittest cases (including all 27 actual source rows with matching endpoints), PASS.
- Actual C2 corpus rerun with corrected accepted intervals: 23 cities, 37,507 → 37,536, 27 splits. All intervals outside November preserved; 8 unchanged cities.
- Pinned site-prod build_outputs aggregation executed on both accepted corpora (network imports excluded, no network calls), all 23 cities: non-November monthly equality and corrected counts/time parity PASS. C6 episode_records.summary November count/longest parity PASS. Full live C2 writer/readback, C6 projection including forecast UI, Ask and monthly archives **not yet executed**.
- See proof.json for per-city data, all 27 source-row witnesses, hashes and official intervals.

Reproduce: download artifact 17224149370 (outer ZIP), fetch complete pinned data/ukrainealarm_bridge.json at d5517f57 and export each AIR event as JSON array [city_key,start,end], one per line in stored order. Run:
```sh
python kyiv-air-alerts-grafana/scripts/test_official_history_gap_guard.py
PYTHONPATH=kyiv-air-alerts-grafana/scripts python docs/official-history-gap-20261218/replay.py --artifact c2-shadow-inputs.zip --bridge bridge.jsonl --upstream docs/official-history-gap-20261218/proof.json --out replay-result.json
```
The artifact is an immutable actual-run capture, not a test-generated dataset. No secrets or credentials required for replay.

## Release gate
Draft only. No Neon write, no Netlify deployment, no source or schedule change. Before activation, rebase against current site-prod, run isolated C2 with no database/publish, verify all 23 city source receipts and exact 27 corrections, then use normal guarded C2→C6 selection (preserve physical rows). Validate regenerated daily, weekly, monthly, forecast input, archive and Ask extrema. Verify site-prod and actual production readback; update coordination main only for accepted transition. No routine Netlify deploy necessary unless a separate frontend asset change is required.
