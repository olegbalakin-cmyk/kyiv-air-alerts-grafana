"""Prevent lower-priority historical exports from erasing official AIR gaps.

The static September seam is immutable. Only apply the rule after the seam
and only with a continuous same-city UkraineAlarm bridge. Never change source
records or physical database rows. The normal union adds the official rows.
"""
from __future__ import annotations

from bisect import bisect_right, bisect_left
from datetime import timezone

UTC = timezone.utc
BOUNDARY_TOLERANCE_SECONDS = 2.0  # CSV boundaries are rounded to whole seconds.
LONG_SECONDS = 24 * 3600
UNSUPPORTED_SECONDS = 3600


def _utc(value):
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("official history guard requires aware timestamps")
    return value.astimezone(UTC)


def _interval(alert):
    start, end = _utc(alert.start), _utc(alert.end)
    if start >= end:
        raise ValueError("nonpositive interval at official history guard")
    return start, end


def _union(alerts):
    result = []
    for start, end in sorted(_interval(alert) for alert in alerts):
        if not result or start > result[-1][1]:
            result.append((start, end))
        elif end > result[-1][1]:
            result[-1] = (result[-1][0], end)
    return result


def filter_historical_gap_conflicts(historical, official, *, coverage_floor, continuous, city):
    """Return retained historical rows and explicit evidence for excluded rows.

    An exclusion requires both endpoints to match the outside endpoints of at
    least two separated official intervals. Matching only one endpoint, overlap,
    or duration alone never deletes a row. The caller retains all official
    intervals; genuine long official episodes are not split. Unexplained very
    long historical rows inside covered history fail closed for review.
    """
    historical = list(historical)
    if not continuous:
        return historical, []
    floor = _utc(coverage_floor)
    authoritative = _union(official)
    if not authoritative:
        return historical, []
    starts = [row[0] for row in authoritative]
    ends = [row[1] for row in authoritative]
    retained, evidence = [], []
    for alert in historical:
        start, end = _interval(alert)
        if start < floor:
            retained.append(alert)
            continue
        relevant = authoritative[bisect_right(ends, start):bisect_left(starts, end)]
        dur = (end - start).total_seconds()
        match = (len(relevant) >= 2
                 and abs((relevant[0][0] - start).total_seconds()) <= BOUNDARY_TOLERANCE_SECONDS
                 and abs((relevant[-1][1] - end).total_seconds()) <= BOUNDARY_TOLERANCE_SECONDS)
        if match:
            gap = sum((s - previous_end).total_seconds()
                      for (_, previous_end), (s, _) in zip(relevant, relevant[1:]))
            evidence.append({"city": city, "historical_start": start.isoformat(),
                             "historical_end": end.isoformat(), "gap_seconds": gap,
                             "official": [[s.isoformat(), e.isoformat()] for s, e in relevant]})
            continue
        # A continuous bridge is not proof of source coverage beyond its first
        # and last observed events. A legitimate long official interval covers
        # the whole candidate and is unaffected by this check.
        if dur > LONG_SECONDS and starts[0] <= start and end <= ends[-1]:
            covered = sum((min(e, end) - max(s, start)).total_seconds()
                          for s, e in relevant)
            if dur - covered > UNSUPPORTED_SECONDS:
                raise ValueError(f"{city}: unsupported long historical interval "
                                 f"{start.isoformat()}..{end.isoformat()}; review official evidence")
        retained.append(alert)
    return retained, evidence
