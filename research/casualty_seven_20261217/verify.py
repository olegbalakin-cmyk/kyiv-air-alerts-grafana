"""Run in this directory with gen.py, baseline.csv, master.csv and old.csv from the pinned ref."""
import csv, json, hashlib, io, ast
from pathlib import Path
from datetime import datetime
from urllib.parse import urlparse
import tempfile

def digest(data):
    return 'sha256:'+hashlib.sha256(data).hexdigest()

def encode(obj):
    return json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()

evidence=json.loads(Path('evidence.json').read_text())
header='record_id city_key observed_at attack_date deaths_delta status source_name source_url note candidate_ids incident_id count_kind baseline_credited identity_proof credited_proof'.split()
out=io.StringIO()
writer=csv.DictWriter(out,fieldnames=header,lineterminator='\n')
writer.writeheader()
old=list(csv.DictReader(open('old.csv')))
assert len(old)==1 and old[0]['city_key']=='sumy'
master=list(csv.DictReader(open('master.csv')))
base=list(csv.DictReader(open('baseline.csv')))
assert base[-1]['coverage_through']=='2026-09-15' and master[-1]['month']=='2026-09'
for item in evidence:
    c,d,n=item['city_key'],item['attack_date'],item['count']
    assert 0<n and '2026-09-15'<d<='2026-12-17'
    assert c=='kyiv' or d>'2026-09-18'
    assert all(s['url'].startswith('https://') and s['excerpt'] for s in item['sources'])
    url=item['sources'][0]['url']
    key=c+':'+d+':air'
    credit={'base':base[-1] if c=='kyiv' else master[-1],'existing':old,'city':c,'attack_date':d,'credited':0}
    writer.writerow(dict(zip(header,['review:'+key,c,'2026-12-17T10:36:31+02:00',d,n,'confirmed',urlparse(url).hostname,url,item['note'],digest(encode(item))[7:31],'incident:'+key,'cumulative',0,digest(encode(item)),digest(encode(credit))])))
# Execute the actual offline functions without loading web dependencies.
tree=ast.parse(Path('gen.py').read_text())
tree.body=[node for node in tree.body if not (isinstance(node,ast.Import) and node.names[0].name=='requests' or isinstance(node,ast.ImportFrom) and node.module=='bs4')]
g={'__name__':'offline','__file__':str(Path('gen.py').resolve())}
exec(compile(tree,'gen.py','exec'),g)
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'combined.csv'
    g['REVISIONS_FILE']=path
    with path.open('w') as f:
        f.write(out.getvalue())
        csv.DictWriter(f,fieldnames=header).writerows(old)
    rows=g['load_revisions']()
    eff=g['reconcile_confirmed_revisions'](rows)
    assert len(eff)==len(evidence)+1
    try:
        g['load_revisions']()
        with path.open('a') as f: f.write(out.getvalue().splitlines()[1]+'\n')
        g['load_revisions']()
    except RuntimeError as err: assert 'Duplicate' in str(err)
    else: raise AssertionError('duplicate accepted')
g['BASELINE_FILE']=Path('baseline.csv')
total=0
for c in 'kyiv chernihiv sumy zhytomyr cherkasy poltava vinnytsia'.split():
    if c=='kyiv':
        result=g['build_monthly'](g['load_baseline'](),eff)
    else:
        m=[dict(month=x['month'],deaths=int(x[c])) for x in master]
        result=g['apply_city_revision_overlay']({'monthly':m},eff,c)['monthly']
    for month in ['2026-09','2026-10','2026-11','2026-12']:
        before=(int(master[-1][c])+int(c=='sumy')) if month=='2026-09' else 0
        plus=sum(x['count'] for x in evidence if x['city_key']==c and x['attack_date'].startswith(month))
        assert before+plus==sum(x['deaths'] for x in result if x['month']==month)
        total+=plus
        if plus: print(c,month,before,plus,before+plus)
p=Path('revisions.csv')
if p.exists(): assert p.read_text()==out.getvalue()
else: p.write_text(out.getvalue())
print('PASS',len(evidence),total)
