"""OFF-only Kyiv reconciliation; inputs must be externally verified canonical witnesses.
No HTTP, database, write-back, or publication. Native precision is evidence, not zeros.
"""
from collections import Counter, defaultdict
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo
import hashlib
import json
import re

UTC = timezone.utc
KYIV = ZoneInfo('Europe/Kyiv')
PRECISION = {'minute': 0, 'second': 1, 'fractional': 2, 'unknown': -1}
READER = '82a7cc775ed2f2a6fd0134440db709690f0c04d1'
MUNICIPAL_URL = 'https://data.kyivcity.gov.ua/dataset/bb0f27d3-00e2-414a-9d6e-a8b6633f8a2a/resource/5e4fb8a8-f0c8-4a12-885f-192d1f0dba75/download/airalerts.json'
HISTORY_URL = 'https://kyiv.digital/open-api/air-alert/history'


def boundary(raw, semantics):
    """Preserve the raw text; never invent seconds or resolve an ambiguous local fold."""
    if not isinstance(raw, str):
        raise ValueError('timestamp text required')
    m = re.fullmatch(r'\d{4}-\d\d-\d\d[T ]\d\d:\d\d(?::\d\d(?:\.(\d+))?)?(?:Z|[+-]\d\d:\d\d)?', raw)
    if not m or (m[1] and len(m[1]) > 6):
        raise ValueError('unsupported precision or syntax; retain raw outside normalization')
    dt = datetime.fromisoformat(raw.replace('Z', '+00:00'))
    if dt.tzinfo is None:
        if semantics != 'Europe/Kyiv':
            raise ValueError('naive timestamp without verified semantics')
        candidates = {dt.replace(tzinfo=KYIV, fold=f).astimezone(UTC) for f in (0, 1)}
        candidates = {x for x in candidates if x.astimezone(KYIV).replace(tzinfo=None) == dt}
        if len(candidates) != 1:
            raise ValueError('ambiguous or nonexistent local time')
        dt = candidates.pop()
    elif semantics != 'explicit_offset':
        raise ValueError('offset semantics mismatch')
    return dt.astimezone(UTC)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def load_pinned(raw, expected):
    if not re.fullmatch(r'[0-9a-f]{64}', expected) or digest(raw) != expected:
        raise ValueError('snapshot hash mismatch')
    return json.loads(raw)


def times(row):
    if row['city_key'] != 'kyiv' or row['alert_type'] != 'AIR':
        raise ValueError('only Kyiv closed AIR scope')
    s, e = (boundary(row[k], row[k + '_semantics']) for k in ('start', 'end'))
    if e <= s:
        raise ValueError('nonpositive interval')
    for k in ('start', 'end'):
        if row[k + '_precision'] not in PRECISION or not row[k + '_evidence']:
            raise ValueError('missing native precision evidence')
        # A minute-only representation must really be minute aligned.
        if row[k + '_precision'] == 'minute' and (boundary(row[k], row[k + '_semantics']).second or boundary(row[k], row[k + '_semantics']).microsecond):
            raise ValueError('minute precision inconsistent with timestamp')
    return s, e


def bucket(row):
    return tuple(t.replace(second=0, microsecond=0) for t in times(row))


def legacy_id(row):
    s, e = times(row)
    fmt = lambda d: d.isoformat().replace('+00:00', 'Z')
    return digest(f'kyiv|{fmt(s)}|{fmt(e)}'.encode())[:24]


def ordered(rows):
    return sorted(rows, key=lambda r: times(r))


def validate_corpus(rows):
    if len({r['uid'] for r in rows}) != len(rows) or len({times(r) for r in rows}) != len(rows):
        raise ValueError('duplicate canonical rows; run accepted selector first')
    out = ordered(rows)
    if any(times(a)[1] > times(b)[0] for a, b in zip(out, out[1:])):
        raise ValueError('overlapping canonical input; resolve grouping first')
    return out


def better(old, new):
    ranks = [(PRECISION[old[k+'_precision']], PRECISION[new[k+'_precision']]) for k in ('start', 'end')]
    return all(a >= 0 and b >= a for a, b in ranks) and any(b > a for a, b in ranks)


def reconcile(canonical, exact, *, selector_ref, reviewed_pairs):
    """Only explicit independently reviewed UID pairs; bucket equality alone never suffices.
    reviewed_pairs maps old UID to exact witness UID after source ID or neighborhood review.
    Unmatched/grouping-changing records are held, not inserted. Output remains OFF.
    """
    if selector_ref != READER:
        raise ValueError('accepted selector pin required')
    base = validate_corpus(canonical)
    witnesses = list(exact)
    if len({r['uid'] for r in witnesses}) != len(witnesses):
        raise ValueError('duplicate witness identity')
    by_bucket = defaultdict(list)
    for row in witnesses:
        by_bucket[bucket(row)].append(row)
    base_counts = Counter(map(bucket, base))
    target_counts = Counter(reviewed_pairs.values())
    held, supersessions, output = [], [], []
    for i, old in enumerate(base):
        key = bucket(old)
        candidates = by_bucket[key]
        target = reviewed_pairs.get(old['uid'])
        new = candidates[0] if len(candidates) == 1 else None
        reason = None
        if not new or base_counts[key] != 1:
            reason = 'ambiguous_or_missing_bucket'
        elif old.get('selection') != 'PINNED_GIT_SELECTION_EXACT_NEON_INTERVAL_NOT_SOURCE_RECEIPT':
            reason = 'protected_or_unverified_selector_membership'
        elif new['uid'] != target or target_counts[target] != 1:
            reason = 'independent_one_to_one_review_required'
        elif new.get('source') != 'municipal_exact' or not better(old, new):
            reason = 'no_verified_precision_upgrade'
        elif (i and times(base[i-1])[1] > times(new)[0]) or (i+1 < len(base) and times(new)[1] > times(base[i+1])[0]):
            reason = 'neighborhood_changed'
        if reason:
            output.append(old)
            if candidates:
                held.append({'old_uid': old['uid'], 'reason': reason})
            continue
        replacement = dict(new, uid='proposed-legacy:' + legacy_id(new), selection='OFF_PROPOSAL')
        output.append(replacement)
        supersessions.append({'old': old, 'witness': new, 'proposed_legacy_id': legacy_id(new)})
    # A simultaneous shift can overlap even if individual shifts do not. Fail closed.
    output = validate_corpus(output)
    if len(output) != len(base):
        raise ValueError('count changed')
    used = {x['witness']['uid'] for x in supersessions}
    return {'publication_allowed': False, 'active': output, 'supersessions': supersessions,
            'held': held, 'unmatched_witness_uids': sorted(r['uid'] for r in witnesses if r['uid'] not in used),
            'deltas': deltas(base, output)}


def micros(delta):
    return (delta.days * 86400 + delta.seconds) * 1000000 + delta.microseconds


def daily(rows):
    result = defaultdict(lambda: [0, 0])
    for row in validate_corpus(rows):
        s, e = times(row)
        result[s.astimezone(KYIV).date()][1] += 1
        while s < e:
            day = s.astimezone(KYIV).date()
            midnight = datetime.combine(day + timedelta(days=1), time.min, KYIV).astimezone(UTC)
            end = min(midnight, e)
            result[day][0] += micros(end - s)
            s = end
    return result


def deltas(before, after):
    a, b = daily(before), daily(after)
    if not a and not b:
        return {'day': {}, 'month': {}, 'year': {}, 'all': {}}
    # Exact integer microseconds; absolute is sum of absolute daily net deltas.
    out = {k: defaultdict(lambda: [0, 0, 0]) for k in ('day', 'month', 'year', 'all')}
    for d in sorted(set(a) | set(b)):
        delta, count = b[d][0] - a[d][0], b[d][1] - a[d][1]
        for kind, label in [('day', d.isoformat()), ('month', d.strftime('%Y-%m')), ('year', str(d.year)), ('all', 'all')]:
            item = out[kind][label]
            item[0] += delta
            item[1] += abs(delta)
            item[2] += count
    return {kind: {k: dict(signed_us=v[0], absolute_daily_us=v[1], count_delta=v[2]) for k, v in vals.items()} for kind, vals in out.items()}
