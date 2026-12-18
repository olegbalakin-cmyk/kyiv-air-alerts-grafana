"""Update only the existing test preview route, preserving all other Pages files.
Never modify any production site, separate language roots, archive, or config.
"""
import hashlib,re,sys,shutil,json
from pathlib import Path
pages,src,site,actual,proof=map(Path,sys.argv[1:6]);route=pages/'review-ask-2026-12-14';assert route.is_dir()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
files={str(p.relative_to(pages)):sha(p) for p in pages.rglob('*') if p.is_file()}
version='20261218-episode-records1'
for name in ('ask-inline-core.mjs','ask-inline-calendar.mjs','ask-inline.mjs'):
 s=(src/name).read_text();s=re.sub(r'ask-inline-(core|calendar)\.mjs\?v=[^\'"\s]+',lambda m:'ask-inline-'+m[1]+'.mjs?v='+version,s)
 (route/name).write_text(s)
for name in ('index.html','en/index.html'):
 p=route/name;s=p.read_text();new=re.sub(r'ask-inline\.mjs\?v=[^\'"\s]+','ask-inline.mjs?v='+version,s)
 assert new!=s,name;p.write_text(new)
shutil.copyfile(site/'data/dashboard_data.json',route/'data.json')
shutil.copyfile(actual/'site_derived.json',route/'site_derived.json')
# Some versions use the standalone index in the preview route; keep it consistent.
if (route/'historical-daily-kpi.json').is_file():
 data=json.loads((site/'data/dashboard_data.json').read_text())['historical_daily_kpi'];(route/'historical-daily-kpi.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')))
newfiles={str(p.relative_to(pages)):sha(p) for p in pages.rglob('*') if p.is_file()}
assert set(files)==set(newfiles)
changed={k:v for k,v in newfiles.items() if files[k]!=v}
expected={'review-ask-2026-12-14/'+f for f in ('index.html','en/index.html','ask-inline-core.mjs','ask-inline-calendar.mjs','ask-inline.mjs','data.json','site_derived.json','historical-daily-kpi.json')}
assert set(changed)<=expected and len(changed)>=7
config=json.loads((route/'ask-inline-config.json').read_text());assert config['mode']=='live' and 'air-alerts-ask-journal-preview' in config['endpoint'] and config['origin']=='https://olegbalakin-cmyk.github.io'
(proof/'changed.txt').write_text(''.join(f'{v}  {k}\n' for k,v in sorted(changed.items())))
(proof/'pages-proof.json').write_text(json.dumps({'status':'PREVIEW_BUILD_PASS','changed':sorted(changed),'unchanged':len(files)-len(changed),'config_unchanged':True},indent=2))
print('PREVIEW_BUILD_PASS',len(changed),len(files)-len(changed))
