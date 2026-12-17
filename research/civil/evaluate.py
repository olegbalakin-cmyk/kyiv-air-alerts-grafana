"""Frozen PR controls. Null means withheld, not evidence of zero deaths."""
from pathlib import Path
import json
from context import count_claim

def score(accepted,start,end):
    controls=json.loads(Path(__file__).with_name('controls.json').read_text())
    gold={(city,day):n for _,city,day,n,_ in controls if n and start<=day<=end}
    held={(city,day) for _,city,day,n,_ in controls if not n and start<=day<=end}
    actual={k:d['count'] for k,d in accepted.items()}
    tp=sum(actual.get(k)==n for k,n in gold.items())
    print('control city-days',len(gold),'exact',tp,'missed or wrong',len(gold)-tp,
          'wrong totals',sum(k in gold and gold[k]!=n for k,n in actual.items()),
          'held only hits',len((held-gold.keys()) & actual.keys()),
          'outside labels',len(actual.keys()-gold.keys()-held))
    print('predictions',[(k,v['count'],v['url']) for k,v in accepted.items()])
    for pr in (303,304,305):
        positives=[(n,q) for p,c,d,n,q in controls if p==pr and n and start<=d<=end]
        print(pr,'count only, at least one matching quote',
              sum(any(count_claim(s.lower())==n for s in q) for n,q in positives),'of',len(positives))
    # Report adjacent days separately. Never merge by date proximity alone.
    from datetime import date
    for (city,day),n in actual.items():
        for (c,d),expected in gold.items():
            if c==city and n==expected and abs((date.fromisoformat(d)-date.fromisoformat(day)).days)==1:
                print('possible adjacent-day overlap',city,day,d,n)
