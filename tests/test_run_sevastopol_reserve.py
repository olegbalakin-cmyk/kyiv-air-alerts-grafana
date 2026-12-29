import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock
from test_sevastopol_reserve import t, missing_end
from run_sevastopol_reserve import run

class NetworkFailure(Exception): pass
class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.out=self.root/"proof.json"
        cp=self.root/"checkpoints.json"
        cp.write_text(json.dumps({"sevastopol":{"last_checked_at":t(0).isoformat()}}))
        self.primary=SimpleNamespace(CITY_KEY="sevastopol",EVENTS_FILE=self.root/"events.json",
             history_capture=SimpleNamespace(CHECKPOINTS=cp,enabled=Mock(return_value=True)),
             source_capture_reaches_checkpoint=Mock(return_value=True),
             fetch_recent_messages=Mock(return_value=([],{"_capture_pages":[{"captured_at":t(60).isoformat()}]})))
        self.events=[]
        def primary_main():
            self.primary.fetch_recent_messages()
            self.primary.EVENTS_FILE.write_text(json.dumps({"meta":{"recent_anomalies":self.events},"pairs":[]}))
            cp.write_text(json.dumps({"sevastopol":{"last_checked_at":t(60).isoformat()}}))
        self.primary.main=Mock(side_effect=primary_main)
        self.recover=Mock(return_value={"status":"TEST","publication_allowed":False})
    def invoke(self):
        return run(self.primary,self.out,fetch_errors=(NetworkFailure,),
                   recover=self.recover,clock=lambda:t(61))
    def test_pre_poll_checkpoint_is_used(self):
        self.events=[missing_end()]
        self.invoke()
        self.assertEqual(self.recover.call_args.kwargs["previous"],t(0))
        self.assertEqual(self.recover.call_args.kwargs["primary_state"],"verified")
    def test_primary_failure_retains_failure(self):
        self.primary.fetch_recent_messages.side_effect=NetworkFailure
        with self.assertRaises(NetworkFailure): self.invoke()
        self.assertEqual(self.recover.call_args.kwargs["primary_state"],"fetch_failed")
        self.assertTrue(self.out.is_file())
        self.assertFalse(self.primary.EVENTS_FILE.exists())
    def test_unrelated_failure_no_reserve(self):
        self.primary.main.side_effect=ValueError
        with self.assertRaises(ValueError): self.invoke()
        self.recover.assert_not_called()
    def test_disabled_no_reserve(self):
        self.primary.history_capture.enabled.return_value=False
        self.assertEqual(self.invoke()["status"],"CAPTURE_DISABLED_NO_RESERVE_REQUEST")
        self.recover.assert_not_called()
    def test_continuity_failure(self):
        self.primary.source_capture_reaches_checkpoint.return_value=False
        self.invoke()
        self.assertEqual(self.recover.call_args.kwargs["primary_state"],"continuity_failed")
    def test_no_checkpoint(self):
        self.primary.history_capture.CHECKPOINTS.unlink()
        self.assertEqual(self.invoke()["status"],"NO_PRIMARY_CHECKPOINT_NO_RESERVE_REQUEST")
        self.recover.assert_not_called()
if __name__=="__main__": unittest.main(verbosity=2)
