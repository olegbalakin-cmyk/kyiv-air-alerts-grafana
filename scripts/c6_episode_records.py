"""Add verified completed-episode records to a derived data copy, never fetch or publish.

The caller supplies the same accepted display intervals as the historical daily index.
Validate every complete local day's start count, full started-duration sum and union
seconds, plus all published exploration monthly maxima/starts, before adding fields.
"""
from __future__ import annotations
from collections import defaultdict
from datetime import date, datetime, time, timedelta, timezone
import math
from zoneinfo import ZoneInfo

TZ=ZoneInfo('Europe/Kyiv'); UTC=timezone.utc
SCHEMA='verified-completed-episode-records-v1'

def require(ok, msg):
    if not ok: raise ValueError(msg)

def dt(value):
    a=datetime.fromisoformat(value.replace('Z','+00:00')) if isinstance(value,str) else value
    require(isinstance(a,datetime) and a.tzinfo is not None,'aware timestamp required')
    return a.astimezone(UTC)

def day(a): return a.astimezone(TZ).date()
def midnight(d): return datetime.combine(d,time.min,tzinfo=TZ).astimezone(UTC)
def stamp(a): return a.isoformat().replace('+00:00','Z')
def same(a,b,tol=0.0001): return isinstance(b,(int,float)) and math.isfinite(b) and abs(a-b)<=tol

def normalize(intervals):
    rows=sorted((dt(a),dt(b)) for a,b in intervals)
    require(len(rows)==len(set(rows)),'duplicate accepted interval')
    require(all(a<b for a,b in rows),'nonpositive or unresolved accepted interval')
    return rows

def metrics(rows, from_day, to_day):
    counts=defaultdict(int); full=defaultdict(float); occupied=defaultdict(float)
    begin,stop=midnight(from_day),midnight(to_day+timedelta(days=1))
    merged=[]
    for a,b in rows:
        d=day(a)
        if from_day<=d<=to_day:
            counts[d]+=1;full[d]+=(b-a).total_seconds()
        left,right=max(a,begin),min(b,stop)
        if left>=right:continue
        if merged and left<=merged[-1][1]: merged[-1]=(merged[-1][0],max(right,merged[-1][1]))
        else:merged.append((left,right))
    for a,b in merged:
        while a<b:
            d=day(a);edge=min(b,midnight(d+timedelta(days=1)))
            require(edge>a,'nonadvancing calendar boundary')
            occupied[d]+=(edge-a).total_seconds();a=edge
    return counts,full,occupied

def summary(rows):
    if not rows:return {'completed_count':0,'shortest':None,'longest':None,'first':None,'last':None}
    durations=[(b-a).total_seconds() for a,b in rows]
    def extreme(value):
        winners=[(a,b) for (a,b),d in zip(rows,durations) if d==value]
        return {'duration_seconds':value,'tie_count':len(winners),'dates':sorted({day(a).isoformat() for a,b in winners})}
    def event(row):
        a,b=row
        return {'start_utc':stamp(a),'end_utc':stamp(b),'duration_seconds':(b-a).total_seconds()}
    return {'completed_count':len(rows),'shortest':extreme(min(durations)),'longest':extreme(max(durations)), 'first':event(rows[0]),'last':event(rows[-1])}

def augment_episode_records(index, derived, alerts):
    """Use exactly the index coverage (initial partial day excluded) for all 4 records.
    Existing monthly extrema use their own coverage; add min/count without changing
    any existing statistic. The producer's release binding is added downstream.
    """
    im=index['meta']; em=derived['explorations']['meta']; dc=derived['explorations']['cities']
    keys=set(index['cities']); require(len(keys)==23 and keys==set(alerts)==set(dc),'23-city mismatch')
    require(index['schema']=='verified-historical-daily-start-counts-v1' and im['timezone']==em['timezone']=='Europe/Kyiv' and im['verified_count']==23 and em['city_count']==23,'index schema mismatch')
    records={}; additions=[]; day_checks=month_checks=interval_count=0
    for key in sorted(keys):
        c=index['cities'][key]; city=dc[key]; rows=normalize(alerts[key]); interval_count+=len(rows)
        require(c['status']=='verified' and c['source_type']==city['source_type'] and c['end']==city['analysis_end'],key+': coverage mismatch')
        lo,hi=date.fromisoformat(c['start']),date.fromisoformat(c['end']); observed=date.fromisoformat(city['coverage_start'])
        require(observed in (lo,lo-timedelta(days=1)) and lo<=hi,key+': initial boundary mismatch')
        days=(hi-lo).days+1;counts,full,occupied=metrics(rows,lo,hi)
        require(all(len(c[k])==days for k in ('counts','daily_started_alert_duration_seconds','daily_total_alert_duration_seconds')),key+': index length')
        for i in range(days):
            d=lo+timedelta(days=i)
            require(counts[d]==c['counts'][i] and same(full[d],c['daily_started_alert_duration_seconds'][i]) and same(occupied[d],c['daily_total_alert_duration_seconds'][i]),key+': daily parity '+d.isoformat())
            day_checks+=1
        selected=[(a,b) for a,b in rows if lo<=day(a)<=hi]
        result=summary(selected);require(result['completed_count']==sum(c['counts']),key+': total starts mismatch')
        records[key]={'from':c['start'],'to':c['end'],'source_type':c['source_type'],**result}
        groups=defaultdict(list)
        for a,b in rows:
            if observed<=day(a)<=hi:groups[day(a).strftime('%Y-%m')].append((b-a).total_seconds())
        _,_,monthly_occupied=metrics(rows,observed,hi)
        month_seconds=defaultdict(float)
        for d,v in monthly_occupied.items():month_seconds[d.strftime('%Y-%m')]+=v
        months=set();expected_months=set()
        for i in range((hi-observed).days+1):expected_months.add((observed+timedelta(days=i)).strftime('%Y-%m'))
        for row in city['monthly']:
            m=row['month']; require(m not in months,key+': duplicate month');months.add(m)
            duration=groups[m];maximum=round(max(duration)/60,3) if duration else None
            require(len(duration)==row['alerts_started'] and row['longest_alert_min']==row['max_duration_min'] and (maximum==row['max_duration_min'] or (maximum is not None and same(maximum,row['max_duration_min'],0.0000001))),key+': monthly start/max parity '+m)
            require(same(month_seconds[m],row['alert_hours']*3600,1.801),key+': monthly union seconds parity '+m)
            additions.append((row,{'shortest_alert_seconds':min(duration) if duration else None,'completed_positive_alerts':len(duration)}));month_checks+=1
        require(months==expected_months,key+': month coverage mismatch')
    # Mutate only after all 23 cities pass every check.
    for row,new in additions:
        require(not(set(new)&set(row)),'minima already present');row.update(new)
    require('episode_records' not in derived,'records already present')
    derived['episode_records']={'meta':{'schema':SCHEMA,'city_count':23,'timezone':'Europe/Kyiv','source_ref':im['source_ref'],'source_dashboard_generated_at':im['source_dashboard_generated_at'],'coverage':'verified-complete-local-start-days; completed positive display episodes only'},'cities':records}
    return {'cities':23,'days_checked':day_checks,'monthly_rows_checked':month_checks,'accepted_intervals':interval_count,'verified_starts':sum(r['completed_count'] for r in records.values())}

# Production integration: the reader creates explorations from scratch but copies
# unrelated inherited fields. Never reuse a previous generation's record sidecar.
def refresh_episode_records(index, derived, alerts):
    import copy
    derived.pop('episode_records',None)
    for c in derived.get('explorations',{}).get('cities',{}).values():
        for row in c.get('monthly',[]):
            row.pop('shortest_alert_seconds',None)
            row.pop('completed_positive_alerts',None)
    candidate=copy.deepcopy(derived)
    try:
        result=augment_episode_records(index,candidate,alerts)
    except (ValueError,TypeError,KeyError,AttributeError,OverflowError) as e:
        # Failure isolates the new feature, never preserves stale data or blocks C6.
        print('C6_EPISODE_RECORDS_UNAVAILABLE',type(e).__name__)
        return False
    derived['episode_records']=candidate['episode_records']
    derived['explorations']=candidate['explorations']
    print('C6_EPISODE_RECORDS_PASS',result)
    return True


def patch_generator(raw):
    anchor=b"    candidate=out/'candidate'\n"
    if raw.count(anchor)!=1:
        raise ValueError('EPISODE_GENERATOR_ANCHOR_MISMATCH')
    block=b"    from scripts.c6_episode_records import refresh_episode_records\n    refresh_episode_records(payload['historical_daily_kpi'], derived, {key: [(a.start, a.end) for a in alerts[key]] for key in keys})\n"
    result=raw.replace(anchor,block+anchor)
    compile(result,'neon_json_shadow_generator.py','exec')
    return result
