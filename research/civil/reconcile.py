import csv
from collections import defaultdict

def reconcile(docs,today):
    groups=defaultdict(list)
    review={}
    for url,versions in docs.items():
        d=versions[-1]
        if d.get('regional'):
            review[url]='regional bulletin'
            continue
        if len(d['dates'])!=1 or d['dates'][0]>today:
            review[url]='date'
            continue
        groups[d['city'],d['dates'][0]].append(d)
    confirmed={}
    for key,rows in groups.items():
        counts={d['count'] for d in rows}
        # Different publishers alone do not prove independent sourcing.
        independent=any(
            a.get('origin') and b.get('origin') and a['origin']!=b['origin']
            and a.get('publisher') and b.get('publisher') and a['publisher']!=b['publisher']
            and not (a.get('sha') and a['sha']==b.get('sha'))
            and not (a.get('excerpt') and a['excerpt']==b.get('excerpt'))
            for a in rows for b in rows)
        if len(counts)!=1 or None in counts or 0 in counts:
            reason='ambiguous or conflicting totals'
        elif not any(d['official'] for d in rows) and not independent:
            reason='independence unverified'
        else:
            confirmed[key]=max(rows,key=lambda d:(d['official'],d['observed']))
            continue
        review.update({d['url']:reason for d in rows})
    return confirmed,review

def preview(docs,today,out):
    accepted,review=reconcile(docs,today)
    with (out/'revisions.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow('record_id,city_key,observed_at,attack_date,deaths_delta,status,source_name,source_url,note,candidate_ids'.split(','))
        for (city,day),d in sorted(accepted.items()):
            w.writerow([f'civil:{city}:{day}',city,d['observed'],day,d['count'],'confirmed',d.get('publisher') or 'unknown',d['url'],'shadow replacement snapshot only',d['sha']])
    return review
