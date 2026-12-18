import json,hashlib,subprocess
from pathlib import Path
src=Path('production');p=src/'kyiv-air-alerts-grafana/pages-preview';root=src/'_site'
f=Path('forecast/kyiv-air-alerts-grafana/pages-preview/app.js')
def git_hash(d,p):return subprocess.check_output(['git','-C',str(d),'hash-object',p],text=True).strip()
assert git_hash(src,'kyiv-air-alerts-grafana/pages-preview/app.js')=='fd9023989b57a1a21dd33dd8474be2cf518ffd48'
assert git_hash('forecast','kyiv-air-alerts-grafana/pages-preview/app.js')=='1380cd404b0e7130b7875482180e4635e47bc4e3'
(p/'app.js').write_bytes(f.read_bytes());(root/'app.js').write_bytes(f.read_bytes())
x=p/'index.html';s=x.read_text();assert s.count('app.js?v=20261215-ask-production1')==1
x.write_text(s.replace('app.js?v=20261215-ask-production1','app.js?v=20261218-daily-integer1'))
subprocess.run(['python3',str(src/'kyiv-air-alerts-grafana/scripts/build_bilingual_html.py'),'--source',str(x),'--output-dir',str(root)],check=True)
before=json.load(open('accepted/files.json'));after={str(f.relative_to(root)):hashlib.sha256(f.read_bytes()).hexdigest() for f in root.rglob('*') if f.is_file()}
assert set(after)==set(before)
assert {f for f in after if after[f]!=before[f]}=={'app.js','index.html','en/index.html'}
for name in ('index.html','en/index.html'):assert 'app.js?v=20261218-daily-integer1' in (root/name).read_text()
b=json.load(open('proof/bundle.json'));b['source_changes']=sorted(set(b['source_changes'])|{'kyiv-air-alerts-grafana/pages-preview/app.js'})
assert set(subprocess.check_output(['git','-C','production','diff','--name-only'],text=True).splitlines())==set(b['source_changes'])
b['changed']=sorted(set(b['changed'])|{'app.js'});b['unchanged']-=1
Path('proof/bundle.json').write_text(json.dumps(b));Path('proof/files.json').write_text(json.dumps(after,sort_keys=True))
subprocess.run(['python3',str(src/'kyiv-air-alerts-grafana/scripts/verify_ask_data_release.py'),str(root),'--production'],check=True)
d=json.loads((src/'kyiv-air-alerts-grafana/data/site_derived.json').read_bytes());r=d.pop('episode_records');assert len(r['cities'])==23 and r['meta']['schema']=='verified-completed-episode-records-v1'
Path('current-without-episode.json').write_text(json.dumps(d))
