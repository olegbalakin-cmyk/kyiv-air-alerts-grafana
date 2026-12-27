"""python verify.py /path/to/clean/site-prod/kyiv-air-alerts-grafana"""
from pathlib import Path
import csv, hashlib, json, runpy, sys, tempfile, types
root=Path(__file__).resolve().parent
sys.modules['requests']=types.ModuleType('requests')
sys.modules['bs4']=types.SimpleNamespace(BeautifulSoup=None)
g=runpy.run_path(str(Path(sys.argv[1])/'scripts/update_casualties.py'))
def digest(p):
    return 'sha256:'+hashlib.sha256(p.read_bytes()).hexdigest()
cards={digest(p):json.loads(p.read_bytes()) for p in root.glob('*_2026-*.json')}
rows=list(csv.DictReader((root/'revisions.csv').open()))
assert len(cards)==len(rows)==len(set(x['incident_id'] for x in rows))
assert {x['record_id'] for x in g['load_revisions']()}==set(json.loads((root/'baseline.json').read_text())['existing_revisions'])
for row in rows:
    card=cards[row['identity_proof']]
    assert row['credited_proof']==digest(root/'baseline.json')
    assert all(card[k]==row[k] for k in ('city_key','attack_date'))
    assert card['deaths']==int(row['deaths_delta']) and card['quote_url']==row['source_url'] in card['urls']
    assert card['quote'] and (card['attack_date']>'2026-09-30' or card['city_key']=='zaporizhzhia' and card['attack_date']>'2026-09-18')
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'combined.csv'
    with path.open('w') as f:
        writer=csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(csv.DictReader(g['REVISIONS_FILE'].open()))
        writer.writerows(rows)
    g['load_revisions'].__globals__['REVISIONS_FILE']=path
    effective=g['reconcile_confirmed_revisions'](g['load_revisions']())
    assert len(effective)==1+len(rows)
    base=g['load_validated_city_series']()
    summary=list(csv.DictReader((root/'monthly.csv').open()))
    assert len(set((x['city'],x['month']) for x in summary))==28
    for x in summary:
        c,m=x['city'],x['month']
        before=next((v['deaths'] for v in base[c]['monthly'] if v['month']==m),None)
        assert before==(int(x['before']) if x['before'] else None)
        v=g['apply_city_revision_overlay'](base[c],effective,c)
        after=next((z['deaths'] for z in v['monthly'] if z['month']==m),0)
        assert after==int(x['after_min'] or 0)==(before or 0)+int(x['added'])
print('PASS',len(rows),sum(int(r['deaths_delta']) for r in rows),len(summary))
