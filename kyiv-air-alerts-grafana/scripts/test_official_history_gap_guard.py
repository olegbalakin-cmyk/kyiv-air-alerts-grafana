import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from official_history_gap_guard import filter_historical_gap_conflicts

T=datetime(2026,11,1,tzinfo=timezone.utc)
def r(a,b):
    return SimpleNamespace(start=T+timedelta(seconds=a),end=T+timedelta(seconds=b))
def guard(h,o,continuous=True,floor=T):
    return filter_historical_gap_conflicts(h,o,coverage_floor=floor,continuous=continuous,city='test')

class TestGuard(unittest.TestCase):
    def test_split(self):
        h=r(0,100); o=[r(0.3,10),r(80,100.2)]
        kept, proof=guard([h],o)
        self.assertEqual(kept,[]); self.assertEqual(proof[0]['gap_seconds'],70)
    def test_no_continuity(self):
        h=r(0,100); self.assertEqual(guard([h],[r(0,10),r(80,100)],False),([h],[]))
    def test_pre_seam(self):
        h=r(-1,100); self.assertEqual(guard([h],[r(-1,10),r(80,100)]),([h],[]))
    def test_exact_long_official_is_valid(self):
        h=r(0,100000); self.assertEqual(guard([h],[r(0,100000),r(10,60)]),([h],[]))
    def test_touching_or_overlapping_not_split(self):
        h=r(0,100); self.assertEqual(guard([h],[r(0,40),r(39,100)]),([h],[]))
    def test_one_boundary_not_sufficient(self):
        h=r(0,100); self.assertEqual(guard([h],[r(0,10),r(80,90)]),([h],[]))
    def test_unexplained_long_fails_closed(self):
        with self.assertRaises(ValueError):guard([r(5,100000)],[r(0,10),r(99000,100001)])
    def test_no_official_no_change(self):
        h=r(0,100000); self.assertEqual(guard([h],[]),([h],[]))
    def test_small_gap_is_real(self):
        h=r(0,100); self.assertEqual(len(guard([h],[r(0,40),r(42,100)])[1]),1)
    def test_different_offset_same_utc(self):
        h=r(0,100)
        offset=timezone(timedelta(hours=2))
        o=[SimpleNamespace(start=v.start.astimezone(offset),end=v.end.astimezone(offset)) for v in [r(0,40),r(42,100)]]
        self.assertEqual(len(guard([h],o)[1]),1)

    def test_all_27_actual_upstream_conflicts(self):
        import json
        from pathlib import Path
        proof=json.loads((Path(__file__).resolve().parents[2]/'docs/official-history-gap-20261218/proof.json').read_text())
        self.assertEqual(len(proof['conflicts']),27)
        self.assertEqual(len({x['city'] for x in proof['conflicts']}),15)
        dt=lambda s:datetime.fromisoformat(s.replace('Z','+00:00'))
        for case in proof['conflicts']:
            official=[SimpleNamespace(start=dt(a),end=dt(b)) for a,b in case['official']]
            for row in case['vadimkin_rows']:
                fields=row.split(',')
                original=SimpleNamespace(start=dt(fields[4]),end=dt(fields[5]))
                kept, evidence=guard([original],official)
                self.assertEqual(kept,[],case['city'])
                self.assertAlmostEqual(evidence[0]['gap_seconds'],case['gap_seconds'],places=5)

if __name__=='__main__':unittest.main()
