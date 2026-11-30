import json
import unittest
from precision import *


def row(id, s, e, precision='minute', source='html', **kw):
    return dict(uid=id, city_key='kyiv', alert_type='AIR', source=source,
                start=s, end=e, start_semantics='explicit_offset', end_semantics='explicit_offset',
                start_precision=precision, end_precision=precision, start_evidence='fixture', end_evidence='fixture',
                selection='PINNED_GIT_SELECTION_EXACT_NEON_INTERVAL_NOT_SOURCE_RECEIPT', **kw)


def run(old, exact, review=None):
    return reconcile(old, exact, selector_ref=READER, reviewed_pairs=review or {})


class PrecisionTest(unittest.TestCase):
    def setUp(self):
        self.old = row('old', '2026-11-01T12:00Z', '2026-11-01T12:46Z')
        self.new = row('exact', '2026-11-01T12:00:40.125Z', '2026-11-01T12:46:10.125Z', 'fractional', 'municipal_exact')

    def test_fractional_utc(self):
        self.assertEqual(boundary('2026-11-01T14:00:40.125+02:00', 'explicit_offset').isoformat(), '2026-11-01T12:00:40.125000+00:00')

    def test_no_invented_precision(self):
        self.assertEqual(times(self.old)[0].second, 0)
        self.assertEqual(self.old['start_precision'], 'minute')
        with self.assertRaises(ValueError): boundary('2026-11-01T12:00:00.1234567Z', 'explicit_offset')

    def test_fold_gap(self):
        for val in ('2026-10-25T03:30:00', '2026-03-29T03:30:00'):
            with self.assertRaises(ValueError): boundary(val, 'Europe/Kyiv')

    def test_upgrade_idempotent_readback(self):
        result = run([self.old], [self.new], {'old':'exact'})
        self.assertEqual(len(result['active']), 1)
        self.assertEqual(result['deltas']['all']['all']['signed_us'], -30000000)
        self.assertFalse(result['publication_allowed'])
        self.assertEqual(result['supersessions'][0]['old'], self.old)
        replay = json.loads(json.dumps(result['active']))
        self.assertEqual(run(replay, [self.new], {'old':'exact'})['active'], replay)

    def test_bucket_not_proof(self):
        self.assertEqual(run([self.old], [self.new])['active'], [self.old])

    def test_ambiguity(self):
        other = dict(self.new, uid='other')
        self.assertFalse(run([self.old], [self.new, other], {'old':'exact'})['supersessions'])

    def test_no_downgrade(self):
        self.assertEqual(run([self.new], [self.old], {'exact':'old'})['active'], [self.new])

    def test_unknown_native(self):
        old = dict(self.old, start_precision='unknown')
        self.assertFalse(run([old], [self.new], {'old':'exact'})['supersessions'])

    def test_overlap(self):
        nextrow = row('next', '2026-11-01T12:46Z', '2026-11-01T12:47Z')
        self.assertFalse(run([self.old, nextrow], [self.new], {'old':'exact'})['supersessions'])

    def test_midnight_and_short(self):
        old = row('a', '2026-11-01T21:59Z', '2026-11-01T22:00Z')
        exact = row('b', '2026-11-01T21:59:59.9Z', '2026-11-01T22:00:00.1Z', 'fractional', 'municipal_exact')
        d = run([old], [exact], {'a':'b'})['deltas']
        self.assertEqual(d['day']['2026-11-01']['signed_us'], -59900000)
        self.assertEqual(d['day']['2026-11-02']['signed_us'], 100000)
        self.assertEqual(d['month']['2026-11']['absolute_daily_us'], 60000000)
        self.assertEqual(d['year']['2026']['count_delta'], 0)

    def test_dst_day(self):
        a = row('a', '2026-10-24T21:00Z', '2026-10-25T22:00Z', 'second')
        self.assertEqual(daily([a])[datetime(2026,10,25).date()][0], 25*3600*1000000)

    def test_frozen_selection(self):
        old = dict(self.old, selection="ACCEPTED_B2_FROZEN_VIEW")
        self.assertFalse(run([old], [self.new], {"old":"exact"})["supersessions"])

    def test_duplicate_input(self):
        with self.assertRaises(ValueError): run([self.old, dict(self.old, uid='x')], [])

    def test_pin(self):
        with self.assertRaises(ValueError): reconcile([self.old], [], selector_ref='wrong', reviewed_pairs={})
        with self.assertRaises(ValueError): load_pinned(b'[]', '0'*64)
        self.assertEqual(load_pinned(b'[]', digest(b'[]')), [])


if __name__ == '__main__': unittest.main()
