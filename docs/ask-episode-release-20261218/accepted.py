import json,subprocess
from pathlib import Path
src='26b69066e7fac91068dc84d002b915202d1e0658'
deploy='6b253cb9efd978af1b4d3d60'
ident='ASK-EPISODE-RECORDS-DAILY-FORECAST-LIVE-2026-12-18'
p=Path('PROJECT_STATE.md');s=p.read_text()
s=s.replace('ASK-EPISODE-RECORDS-C6-PUBLISHED-2026-12-18**.',ident+'**.',1)
s=s.replace('**Ask episode records PREVIEW:** shortest/longest/first/last completed episodes, UK/EN; #308 draft preview PASS by owner, negative automated check inconclusive; frozen Dec18. C6 #310 merged; actual C6 #50288800607 published; preflight PASS; Worker/site pending.','**Ask episode records LIVE:** shortest/longest/first/last completed episodes, UK/EN; C6 #50288800607 published; Worker/site release #50310385303 PASS.')
s=s.replace('**Daily forecast tooltip TEST PASS, not LIVE:** per-day integer counts and localized full-day duration labels; raw chart values and weekly/monthly/quarterly tooltips unchanged. Owner GO required.','**Daily forecast tooltip LIVE:** integer daily counts and localized duration labels; raw values and longer-period means unchanged, #50310385303 PASS.')
s=s.replace('locked Netlify 6b228df0d752650278727dc5','locked Netlify '+deploy)
s=s.replace('Ask episode records: owner GO for C6/Worker/site received. C6 publication PASS. Rebind exact candidate to current site-prod, then Worker and one guarded Netlify deploy.','Ask episode records: LIVE; positive human Turnstile retest and next routine C6 proof pending.')
s=s.replace('Daily forecast tooltip: await owner production GO; port only the verified frontend diff onto the then-current site-prod and recheck the release guards. No deployment authorized by this test.','Daily forecast tooltip: LIVE; monitor daily integer display and retain raw precision.')
assert '**Ask episode records LIVE:**' in s and '**Daily forecast tooltip LIVE:**' in s and ident+'**.' in s
record='- Owner GO; #50310385303 SUCCESS, proof #17230894808 SHA256 3e3e6db85106e08ea4c30920bd3b6044413b9fe59c2d592e5336398baa1402d0; site-prod@'+src+', Netlify '+deploy+' READY/published/locked. C6 #50288800607 published 23-city records. 184 answers, 24 Ask browser cases, 28 chart cases, 56 assets/50 pages and UK/EN live smoke PASS; prior/new Worker protection, code readback, settings unchanged; monthly 28-blob pin simulation PASS. No Neon, source collection or schedule changes. Human positive Turnstile pending.'
s=s.replace('<!-- coordination:history:start -->','<!-- coordination:history:start -->\n## '+ident+'\n'+record+'\n')
p.write_text(s)
p=Path('CHANGELOG.md');s=p.read_text().replace('<!-- coordination:history:start -->','<!-- coordination:history:start -->\n\n### '+ident+'\n'+record);p.write_text(s)
p=Path('ops/seo_monthly_frontend_pin.json');old=json.loads(p.read_bytes());new=json.loads(Path('../release-proof/monthly-pin-candidate.json').read_bytes())
assert old['approved_deploy']=='6b228df0d752650278727dc5' and new['approved_source']==src and len(old['blobs'])==len(new['blobs'])==28
changed=[k for k in old['blobs'] if old['blobs'][k]!=new['blobs'][k]];assert len(changed)==6
for k,v in new['blobs'].items():assert subprocess.check_output(['git','rev-parse',src+':'+k],text=True).strip()==v
new['approved_deploy']=deploy;p.write_text(json.dumps(new,indent=2)+'\n')
