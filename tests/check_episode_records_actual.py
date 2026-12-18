"""Read-only, same accepted C6 evidence, additive/repeat-generation proof."""
import copy,json,sys,ast,hashlib
from pathlib import Path
from collections import defaultdict
from scripts.c6_episode_records import refresh_episode_records,dt,day
p, reader, prev=map(Path,sys.argv[1:4])
read=lambda f:json.loads(f.read_text())
manifest=read(p/'sha256_manifest.json')
for name,sha in manifest['files'].items():
 f=(p/name).resolve();assert f.is_relative_to(p.resolve())
 assert hashlib.sha256(f.read_bytes()).hexdigest()==sha
assert read(p/'verdict.json')['status']=='PASS'
d=read(p/'candidate/dashboard_data.json')
derived=read(p/'candidate/site_derived.json')
bycity=defaultdict(list)
for row in read(p/'projection_lineage.json'):
 assert row['physical_uids']
 bycity[row['city_key']].append((row['start_utc'],row['end_utc']))
idx=d['historical_daily_kpi'];original=copy.deepcopy(derived)
# Validate the actual generated reader has exactly one call, after index generation.
s=reader.read_text();assert s.count("refresh_episode_records(payload['historical_daily_kpi'], derived, {key: [(a.start, a.end) for a in alerts[key]] for key in keys})")==1
assert s.index("source_dashboard_generated_at=payload['meta']['generated_at']")<s.index("refresh_episode_records(payload")<s.index("candidate=out/'candidate'")
ast.parse(s)
assert refresh_episode_records(idx,derived,bycity)
expected=read(prev)
assert derived['episode_records']==expected['episode_records']
for k, c in derived['explorations']['cities'].items():
 assert c['monthly']==expected['explorations']['cities'][k]['monthly']
# Next refresh starts with inherited previous sidecar; must replace, not fail.
saved=copy.deepcopy(derived)
assert refresh_episode_records(idx,derived,bycity)
assert derived==saved
# Missing source data => preserve all existing fields and omit stale new records.
bad=copy.deepcopy(bycity)
city=idx['cities']['kyiv']
witness=next(i for i,(a,b) in enumerate(bad['kyiv']) if city['start']<=day(dt(a)).isoformat()<=city['end'])
bad['kyiv'].pop(witness)
assert not refresh_episode_records(idx,derived,bad)
assert derived==original
print('ACTUAL_INTEGRATION_REPEAT_AND_FAIL_CLOSED_PASS',len(idx['cities']))
