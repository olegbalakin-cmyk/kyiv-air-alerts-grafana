import importlib.util
import io
import json
import os
import unittest
import zipfile
from pathlib import Path
from uuid import uuid5, NAMESPACE_URL

from scripts.c6_exact_retry_compat import patch_reader

if not os.environ.get('C6_PINNED_READER') or not os.environ.get('C6_PINNED_SELECTOR'):
    raise unittest.SkipTest('pinned C6 reader checkout required')

RAW = Path(os.environ['C6_PINNED_READER']).read_bytes()
reader = {'__name__': 'pinned_reader'}
exec(compile(patch_reader(RAW), 'pinned_reader.py', 'exec'), reader)
resolve = reader['resolve_c2_retry_anchor']
Blocked = reader['ShadowBlocked']
spec = importlib.util.spec_from_file_location('selector', os.environ['C6_PINNED_SELECTOR'])
selector = importlib.util.module_from_spec(spec)
spec.loader.exec_module(selector)

BRANCH = 'test-branch'
CORPUS = 'a' * 64
STAMP = '2026-12-29T02:13:00Z'
READ_AT = '2026-12-29T03:28:00Z'
RUN = '0354d7fe-e85d-4f10-b2e5-3d0a451e0f72'
RECEIPT = dict(persistence_status='already_persisted', run_id=None, episodes_inserted=0,
               episodes_updated=0, writes=0, episodes_existing=38657,
               canonical_episode_count=38657, corpus_sha256=CORPUS)
ANCHOR = dict(run_id=RUN, db_branch=BRANCH, status='succeeded',
              parameters={'corpus_sha256': CORPUS}, ingest_committed_at=STAMP)

class RetryTests(unittest.TestCase):
    def test_exact_retry_uses_prior_commit(self):
        self.assertEqual(resolve(RECEIPT, [ANCHOR], BRANCH, READ_AT), ANCHOR)

    def test_wrong_branch_status_corpus_or_missing_timestamp_rejected(self):
        for change in (dict(db_branch='ancestor'), dict(status='failed'),
                       dict(parameters={'corpus_sha256': 'b'*64}), dict(ingest_committed_at=None)):
            with self.subTest(change=change), self.assertRaisesRegex(Blocked, 'C2_RETRY_CORPUS_RUN_NOT_IN_SNAPSHOT'):
                resolve(RECEIPT, [dict(ANCHOR, **change)], BRANCH, READ_AT)

    def test_wrong_receipt_rejected(self):
        for change in (dict(writes=1), dict(episodes_existing=0), dict(episodes_inserted=1),
                       dict(episodes_updated=1), dict(persistence_status='persisted')):
            with self.subTest(change=change), self.assertRaisesRegex(Blocked, 'C2_RETRY_RECEIPT_INVALID'):
                resolve(dict(RECEIPT, **change), [ANCHOR], BRANCH, READ_AT)

    def test_no_commit_and_future_commit_rejected(self):
        with self.assertRaisesRegex(Blocked, 'C2_RETRY_CORPUS_RUN_NOT_IN_SNAPSHOT'):
            resolve(RECEIPT, [], BRANCH, READ_AT)
        with self.assertRaisesRegex(Blocked, 'C2_RETRY_COMMIT_AFTER_SNAPSHOT'):
            resolve(RECEIPT, [dict(ANCHOR, ingest_committed_at='2026-12-30T00:00:00Z')], BRANCH, READ_AT)

    def test_latest_valid_commit_selected(self):
        older = dict(ANCHOR, ingest_committed_at='2026-12-28T02:00:00Z')
        self.assertEqual(resolve(RECEIPT, [older, ANCHOR], BRANCH, READ_AT), ANCHOR)

    def test_reader_pin_rejects_drift(self):
        with self.assertRaisesRegex(ValueError, 'C6_RETRY_READER_PIN_MISMATCH'):
            patch_reader(RAW + b'\n')

    def test_exact_selection_preserves_later_mutation_gate(self):
        episode = dict(legacy_episode_id="1", city_key="kyiv", alert_type="AIR",
                       episode_state="closed", canonicalization_version=selector.VERSION,
                       start_at="2026-12-28T01:00:00Z", end_at="2026-12-28T01:10:00Z")
        row = dict(episode, uid=RUN, created_at=STAMP, updated_at=STAMP)
        late = dict(row, legacy_episode_id="2", created_at=READ_AT, updated_at=READ_AT)
        run = resolve(RECEIPT, [ANCHOR], BRANCH, READ_AT)
        retained, proof = selector.select_c2_canonical_closed([episode], [row, late],
            city_keys=["kyiv"], ingest_committed_at=run["ingest_committed_at"])
        self.assertEqual(retained, [row])
        self.assertEqual(proof["post_c2_inserted_rows_not_selected"], 1)
        with self.assertRaisesRegex(selector.SelectionBlocked, "CANONICAL_SNAPSHOT_OUTRUNS_C2"):
            selector.select_c2_canonical_closed([episode], [dict(row, updated_at=READ_AT)],
                city_keys=["kyiv"], ingest_committed_at=run["ingest_committed_at"])

    def test_real_failed_archive_offline(self):
        path = os.environ.get('C6_FAILED_REPLAY_ZIP')
        if not path:
            self.skipTest('optional immutable incident artifact replay')
        with zipfile.ZipFile(path) as outer:
            with zipfile.ZipFile(io.BytesIO(outer.read('c2-shadow-inputs.zip'))) as z:
                receipt = json.loads(z.read('receipt.json'))
                payload = json.loads(z.read('payload.json'))
        self.assertEqual(receipt['run_id'], None)
        self.assertEqual(receipt['canonical_episode_count'], 38657)
        episodes = [e for city in payload['cities'].values() for e in city['episodes']]
        # Synthetic readback rows; never treated as physical Neon proof.
        rows = [dict(e, uid=str(uuid5(NAMESPACE_URL,e['legacy_episode_id'])),
                     created_at=STAMP, updated_at=STAMP) for e in episodes]
        anchor = dict(ANCHOR, db_branch=receipt['db_branch'], parameters={'corpus_sha256': receipt['corpus_sha256']})
        run = resolve(receipt, [anchor], receipt['db_branch'], READ_AT)
        retained, evidence = selector.select_c2_canonical_closed(episodes, rows,
            city_keys=list(payload['cities']), ingest_committed_at=run['ingest_committed_at'])
        self.assertEqual(len(retained), 38657)
        self.assertEqual(evidence['cities'], 23)
        damaged = list(rows)
        damaged[0] = dict(rows[0], updated_at=READ_AT)
        with self.assertRaisesRegex(selector.SelectionBlocked, 'CANONICAL_SNAPSHOT_OUTRUNS_C2'):
            selector.select_c2_canonical_closed(episodes, damaged, city_keys=list(payload['cities']),
                                               ingest_committed_at=run['ingest_committed_at'])

if __name__ == '__main__':
    unittest.main()
