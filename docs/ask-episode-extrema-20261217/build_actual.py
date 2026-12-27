"""Generate test-only data from the exact published C6 physical proof and pinned site.
No database, collector, source network, or publisher calls. All raw data stays in CI.
"""
import hashlib,json,sys,copy
from pathlib import Path
from collections import defaultdict
from episode_records import augment_episode_records

artifact,site,out=map(Path,sys.argv[1:4])
load=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
raw=artifact/'c6-live-proof'; prepared=artifact/'c6-prepared'
manifest=load(raw/'sha256_manifest.json');assert manifest['schema']=='isolated-neon-shadow-proof-v1'
# Verify the full immutable proof content, not any input after a live refresh.
for name,want in manifest['files'].items():
 p=(raw/name).resolve();assert p.is_relative_to(raw.resolve()) and sha(p)==want,name
verdict=load(raw/'verdict.json');assert verdict['status']=='PASS' and verdict['publication_allowed'] is False
report=load(prepared/'REPORT.json');assert report['c2_run_id']==50232528363 and report['production_git_push_executed'] is False
assert report['c2_corpus_sha256']==verdict['c2_corpus_sha256']
assert report['c2_run_attempt']==1
p=site/'data';dash=load(p/'dashboard_data.json');derived=load(p/'site_derived.json');index=dash['historical_daily_kpi'];authority=dash['meta']['publication_authority'];rel=authority['release_manifest_sha256']
assert authority['publication_allowed'] is True and authority['scope']=='PRODUCTION_NEON_GIT_RELEASE' and authority['delivery']=='site-prod-git' and authority['dst_simulation'] is False and authority['source_fallback'] is False
assert derived['meta']['publication_authority']['release_manifest_sha256']==rel==index['meta']['release_manifest_sha256']
# Publisher changes authority/binding metadata; compare numerical payloads exactly.
proofdash=load(raw/'candidate/dashboard_data.json');proofderived=load(raw/'candidate/site_derived.json')
assert proofdash['historical_daily_kpi']['cities']==index['cities'],'physical proof daily index differs from published index'
assert proofderived['explorations']==derived['explorations'],'physical proof explorations differ from published explorations'
assert proofdash['meta']['generated_at']==dash['meta']['generated_at'],'generation differs'
lineage=load(raw/'projection_lineage.json');bycity=defaultdict(list)
for r in lineage:
 assert isinstance(r['physical_uids'],list) and r['physical_uids'],'no source lineage'
 bycity[r['city_key']].append((r['start_utc'],r['end_utc']))
result=augment_episode_records(index,derived,bycity)
# Prove only additive changes: drop new data keys and compare to exact originals.
original=load(p/'site_derived.json');shadow=copy.deepcopy(derived);del shadow['episode_records']
for city in shadow['explorations']['cities'].values():
 for row in city['monthly']:del row['shortest_alert_seconds'];del row['completed_positive_alerts']
assert shadow==original,'original aggregates changed'
assert not out.exists();out.mkdir(parents=True)
(out/'site_derived.json').write_text(json.dumps(derived,ensure_ascii=False,separators=(',',':'),allow_nan=False))
records=derived['episode_records']['cities']
summary={'status':'ACTUAL_DATA_PASS','source_run':50232528363,'pinned_site':'b7cef78c66cb3df8c5a28acf42dd22324fa1c684','source_manifest':rel,'lineage_sha256':manifest['files']['projection_lineage.json'],'derived_input_sha256':sha(p/'site_derived.json'),'derived_output_sha256':sha(out/'site_derived.json'),**result,'record_cities':sorted(records),'producer_scope':'test only; publication off'}
(out/'actual-proof.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary))
# Save just aggregate record witnesses, not the physical UID or raw intervals.
(out/'record-witnesses.json').write_text(json.dumps(records,indent=2))
