import csv
from collections import defaultdict

def reconcile(docs,today):
    groups=defaultdict(list)
    review={}
    for url,versions in docs.items():
        d=versions[-1]
        if len(d['dates'])!=1 or d['dates'][0]>today:
            review[url]='date'
            continue
        groups[d['city'],d['dates'][0]].append(d)
    confirmed={}
    for key,rows in groups.items():
        counts={d['count'] for d in rows}
        # Different publishers alone do not prove independent sourcing.
        origins={d.get('origin') for d in rows if d.get('origin')}
        media={d.get('publisher') for d in rows if d.get('origin') and d.get('publisher')}
        if len(counts)!=1 or None in counts or 0 in counts:
            reason='ambiguous or conflicting totals'
        elif not any(d['official'] for d in rows) and min(len(origins),len(media))<2:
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
            w.writerow([f'civil:{city}:{day}',city,d['observed'],day,d['count'],'confirmed','NPU' if d['official'] else 'media',d['url'],'shadow replacement snapshot only',d['sha']])
    return review
