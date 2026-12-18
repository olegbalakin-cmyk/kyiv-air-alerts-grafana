"""Offline audit of the immutable C2 payload and full same-run UkraineAlarm store."""
import argparse, collections, hashlib, io, json, zipfile
from datetime import datetime, date, timedelta
from types import SimpleNamespace
from zoneinfo import ZoneInfo
from official_history_gap_guard import filter_historical_gap_conflicts

D=lambda x:datetime.fromisoformat(x.replace('Z','+00:00'))
TZ=ZoneInfo('Europe/Kyiv')
def r(a,b):return SimpleNamespace(start=D(a),end=D(b))
def fmt(a):return a.isoformat().replace('+00:00','Z')
def sha(x):return hashlib.sha256(x).hexdigest()
def period(rows, lo, hi):
    lo=datetime.fromisoformat(lo).replace(tzinfo=TZ);hi=datetime.fromisoformat(hi).replace(tzinfo=TZ)
    count=sum(lo<=a<hi for a,b in rows)
    seconds=sum(max(0,(min(b,hi)-max(a,lo)).total_seconds()) for a,b in rows if a<hi and b>lo)
    longest=max(((b-a).total_seconds() for a,b in rows if lo<=a<hi),default=0)
    return dict(count=count,hours=round(seconds/3600,6),mean_hours_per_day=round(seconds/3600/((hi.date()-lo.date()).days),6),longest_hours=round(longest/3600,6))

def main():
    p=argparse.ArgumentParser();p.add_argument('--artifact',required=True);p.add_argument('--bridge',required=True);p.add_argument('--upstream',required=True);p.add_argument('--out',required=True);args=p.parse_args()
    with zipfile.ZipFile(args.artifact) as z: nested=z.read('c2-shadow-inputs.zip')
    with zipfile.ZipFile(io.BytesIO(nested)) as z: payload_bytes=z.read('payload.json')
    payload=json.loads(payload_bytes)
    by=collections.defaultdict(list)
    bridge_bytes=open(args.bridge,'rb').read()
    for l in bridge_bytes.splitlines():
        k,a,b=json.loads(l);by[k].append(r(a,b))
    matches=json.load(open(args.upstream))
    if isinstance(matches,dict):
        matches=[dict(city=x['city'],start=x['historical_start'],end=x['historical_end'],rows=x['vadimkin_rows']) for x in matches['conflicts']]
    evidence=[]; report={}; total0=total1=0
    for city,c in payload['cities'].items():
        rows=[r(e['start_at'],e['end_at']) for e in c['episodes']]
        kept, proof=filter_historical_gap_conflicts(rows,by[city],coverage_floor=D('2026-09-17T00:00:00+03:00'),continuous=city in by,city=city)
        before=sorted((x.start,x.end) for x in rows); after=sorted([(x.start,x.end) for x in kept]+[(D(a),D(b)) for x in proof for a,b in x['official']])
        assert all(a<b for a,b in after)
        assert all(x[1]<y[0] for x,y in zip(after,after[1:])),city
        assert {row for row in before if not any(row==(D(x['historical_start']),D(x['historical_end'])) for x in proof)}<=set(after)
        total0+=len(before);total1+=len(after)
        for x in proof:
            raw=next(m for m in matches if m['city']==city and D(m['start'])==D(x['historical_start']) and D(m['end'])==D(x['historical_end']))
            assert raw['rows'],x
            # Exercise the filter on the actual lower-priority CSV row, not just C2.
            source_candidates=[r(y.split(',')[4],y.split(',')[5]) for y in raw['rows']]
            for source in source_candidates:
                _,src=filter_historical_gap_conflicts([source],by[city],coverage_floor=D('2026-09-17T00:00:00+03:00'),continuous=True,city=city)
                assert len(src)==1,(city,source)
            x['vadimkin_rows']=raw['rows']; evidence.append(x)
        report[city]={'changes':len(proof),'before':period(before,'2026-11-01','2026-12-01'),'after':period(after,'2026-11-01','2026-12-01'),'intervals_before':len(before),'intervals_after':len(after)}
    assert len(report)==23 and len(evidence)==27 and sum(v['changes']>0 for v in report.values())==15
    assert total0==37507 and total1==37536
    result={'proof':'offline; not live publication','payload_sha256':sha(payload_bytes),'bridge_events':sum(map(len,by.values())),'bridge_jsonl_sha256':sha(bridge_bytes),'cities':23,'intervals_before':total0,'intervals_after':total1,'conflicts':evidence,'monthly':report}
    json.dump(result,open(args.out,'w'),indent=2,ensure_ascii=False)
    print('PASS',len(report),'cities',len(evidence),'conflicts',total0,'->',total1)
    for k,v in report.items():
        if v['changes']:print(k,v['changes'],v['before'],v['after'])
if __name__=='__main__':main()
