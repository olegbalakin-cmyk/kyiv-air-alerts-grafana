"""Integration with pinned primary parser + actual same-run C2 capture, no DB/HTTP."""
import base64
import hashlib
import json
import os
from pathlib import Path
from unittest.mock import Mock, patch
from tempfile import TemporaryDirectory
import unittest
from html import escape
from datetime import timedelta
import sevastopol_reserve_integration as x
import sevastopol_reserve as reserve
from test_sevastopol_reserve import t, page, reserve as signal
import add_sevastopol_exact as primary

def primary_page(entries,checked):
    html=''.join(f'<div class="tgme_widget_message_wrap"><div class="tgme_widget_message" data-post="razvozhaev/{i}"><div class="tgme_widget_message_text">{escape({"start":"Внимание всем! Воздушная тревога!","end":"Отбой воздушной тревоги","other":"News"}[k])}</div><time datetime="{t(m).isoformat()}"></time></div></div>' for i,m,k in entries)
    raw=html.encode()
    return [{"url":primary.SOURCE_URL,"started_at":(checked-timedelta(seconds=1)).isoformat(),
        "captured_at":checked.isoformat(),"body_sha256":hashlib.sha256(raw).hexdigest(),
        "body_base64":base64.b64encode(raw).decode()}]
def cp(m=0):
    return {"source_key":"sevastopol_history","source_identity":{"url":primary.SOURCE_URL,"channel":"razvozhaev"},
           "last_checked_at":t(m).isoformat(),"source_sha256":"a"*64}
def fixture(restored=False, conflict=False,checked=60):
    rows=[(11,-15,"start"),(12,-5,"end"),(13,10,"start")]
    if restored: rows.append((14,21 if conflict else 20,"end"))
    rows.extend([(15,30,"start"),(16,40,"end")]+[(20+i,41,"other") for i in range(25)])
    pages=primary_page(rows,t(checked))
    pairs,anomalies=primary.pair_recent(primary.parse_page(base64.b64decode(pages[0]["body_base64"]).decode()))
    return pages,pairs,anomalies
def secondary():
    return [page([signal(1,-10,"other"),signal(2,10,"start"),signal(3,20,"end"),signal(4,30,"start")])]
def row(pages,proofs,previous,checked):
    ext={"schema":x.SCHEMA,"proofs":proofs}
    return {"city_key":"sevastopol","source_key":"sevastopol_history","pages":pages,
            "previous_checkpoint":previous,"previous_checked_at":previous["last_checked_at"],
            "last_checked_at":t(checked).isoformat(),"sevastopol_reserve":ext,
            "sevastopol_reserve_sha256":x.digest(ext)}
class Proof(unittest.TestCase):
    def stage(self):
        pages,pairs,anomalies=fixture()
        current={p["start_id"]:p for p in pairs}
        collector=Mock(return_value=secondary())
        un,proofs,status=x.apply_recovery(primary,current,anomalies,original_store=[],pages=pages,
                previous=cp(),collector=collector,clock=lambda:t(65))
        self.assertEqual(un,[]);self.assertEqual(len(proofs),1);collector.assert_called_once()
        return pages,current,proofs
    def test_real_c2_collector_hooks_and_record(self):
        if os.environ.get("RESERVE_PINNED_READER")=="1": self.skipTest("writer hook is tested in integration checkout")
        import run_sevastopol_integrated as adapter
        pages,pairs,anomalies=fixture()
        messages=x.primary_messages(primary,pages)
        with TemporaryDirectory() as td:
            root=Path(td); events=root/"events.json"; checkpoints=root/"checkpoints.json"
            corrections=root/"corrections.json"; payload=root/"payload.json"; report=root/"report.json"
            events.write_text(json.dumps({"meta":{},"pairs":pairs}))
            checkpoints.write_text(json.dumps({"sevastopol":cp()}))
            corrections.write_text('{"corrections":[]}')
            def main():
                store,meta=primary.update_event_store()
                payload.write_text(json.dumps({"cities":{"sevastopol":{"episodes":store["pairs"]}}}))
                captured=meta.pop("_capture_pages")
                primary.history_capture.record(primary.CITY_KEY,"sevastopol_history",
                    {"url":primary.SOURCE_URL,"channel":"razvozhaev"},captured,meta["_completed_air"],
                    continuity=primary.capture_continuity_eligible(store["meta"]["recent_anomalies"],captured))
            with patch.dict(os.environ,{"C2_HISTORY_CAPTURE_ENABLED":"true","MULTICITY_CANONICAL_PAYLOAD_PATH":str(payload)}), \
                patch.object(primary,"EVENTS_FILE",events),patch.object(primary,"CORRECTIONS_FILE",corrections), \
                patch.object(primary.history_capture,"CHECKPOINTS",checkpoints), \
                patch.object(primary,"fetch_recent_messages",return_value=(messages,{"_capture_pages":pages})), \
                patch.object(primary,"main",side_effect=main):
                adapter.run(primary,report,fetch_errors=(OSError,),collector=Mock(return_value=secondary()),clock=lambda:t(65))
            obj=json.loads(payload.read_text())
            receipt=obj["historical_source_receipts"]["sevastopol"]
            self.assertTrue(receipt["continuity_verified"])
            self.assertEqual(len(receipt["completed_air"]),2)
            self.assertEqual(len(obj["cities"]["sevastopol"]["episodes"]),3)
            self.assertEqual(json.loads(report.read_text())["status"],"ANCHORED_REPAIR_C2_REPLAY_PASS")
    def test_primary_to_c2_replay(self):
        pages,current,proofs=self.stage()
        self.assertEqual(len(current),3)
        r=row(pages,proofs,cp(),60)
        self.assertEqual(x.verify_extension(primary,r,list(current.values()),read_at=t(65),
             stored=list(current.values())),{("missing_end",13,15)})
        # The existing receipt keeps the original unaltered primary evidence.
        self.assertEqual(len(primary.pair_recent(x.primary_messages(primary,pages))[0]),2)
    def test_c2_contract_and_active23(self):
        from scripts.c6_history_freshness import verified_capture_sources
        pages,current,proofs=self.stage()
        r=row(pages,proofs,cp(),60)
        import c2_history_capture as cap
        rawpairs=primary.pair_recent(x.primary_messages(primary,pages))[0]
        completed=[{"start":a.isoformat(),"end":b.isoformat()} for a,b in sorted({x.interval(p) for p in rawpairs})]
        identity={"github_run_id":123,"github_run_attempt":1,"workflow_sha":"a"*40,"input_sha":"b"*40}
        r.update(identity, schema=cap.SCHEMA,publication_allowed=False,
            source_identity={"url":primary.SOURCE_URL,"channel":"razvozhaev"},
            source_payload_kind="captured-response-pages-v1",source_sha256=cap.fingerprint(pages),
            completed_air=completed,completed_air_sha256=cap.fingerprint(completed),
            oldest_fetched_completed_air_start=completed[0]["start"],
            previous_checkpoint_sha256=cap.fingerprint(cp()),last_error=None,continuity_verified=True)
        payload={"history_capture_contract":cap.SCHEMA,"historical_source_receipts":{"sevastopol":r},
            "cities":{"sevastopol":{"episodes":list(current.values())}}}
        evidence=verified_capture_sources(payload,identity,read_at=t(65))
        self.assertTrue(evidence["sevastopol"]["full_receipt_verified"])
        if os.environ.get("RESERVE_PINNED_READER")!="1":
            from scripts.active23_live_sidecar import sev_open
            stored={"pairs":list(current.values()),"meta":{"recent_anomalies":[]}}
            started,_=sev_open(r,pages,[base64.b64decode(p["body_base64"]) for p in pages],t(60),stored)
            self.assertIsNone(started)
    def test_canonical_corpus_must_contain_repair(self):
        pages,current,proofs=self.stage();current.pop(13)
        with self.assertRaisesRegex(ValueError,"RESERVE_CORPUS_MEMBERSHIP"):
            x.verify_extension(primary,row(pages,proofs,cp(),60),list(current.values()),read_at=t(65))
    def test_tamper_fails_hash_and_replay(self):
        pages,current,proofs=self.stage()
        r=row(pages,proofs,cp(),60)
        r["sevastopol_reserve"]["proofs"][0]["proposal"]["end"]=t(22).isoformat()
        with self.assertRaisesRegex(ValueError,"RESERVE_EXTENSION_SHA"):
            x.verify_extension(primary,r,list(current.values()),read_at=t(65))
        r["sevastopol_reserve_sha256"]=x.digest(r["sevastopol_reserve"])
        with self.assertRaisesRegex(ValueError,"RESERVE_REPLAY_MISMATCH"):
            x.verify_extension(primary,r,list(current.values()),read_at=t(65))
    def test_repeat_without_network(self):
        _,current,proofs=self.stage()
        pages,pairs,anomalies=fixture(checked=120)
        old=list(current.values())
        collector=Mock(side_effect=AssertionError("must not request reserve"))
        un,prior,status=x.apply_recovery(primary,current,anomalies,original_store=old,
            pages=pages,previous=cp(60),collector=collector,clock=lambda:t(125))
        collector.assert_not_called();self.assertEqual(un,[]);self.assertEqual(prior,proofs)
        self.assertTrue(x.verify_extension(primary,row(pages,prior,cp(60),120),list(current.values()),read_at=t(125)))
    def test_primary_returns_exact(self):
        _,current,_=self.stage()
        old=list(current.values())
        pages,pairs,anomalies=fixture(restored=True,checked=120)
        current.update({p["start_id"]:p for p in pairs})
        c=Mock(side_effect=AssertionError("must not query reserve"))
        un,proofs,status=x.apply_recovery(primary,current,anomalies,original_store=old,pages=pages,
                previous=cp(60),collector=c,clock=lambda:t(125))
        c.assert_not_called();self.assertEqual(proofs,[]);self.assertNotIn("correction",current[13])
    def test_primary_returns_conflicting_boundary(self):
        _,current,_=self.stage();old=list(current.values())
        pages,pairs,anomalies=fixture(restored=True,conflict=True,checked=120)
        current.update({p["start_id"]:p for p in pairs})
        with self.assertRaisesRegex(ValueError,"RESERVE_PRIMARY_RETURN_CONFLICT"):
            x.apply_recovery(primary,current,anomalies,original_store=old,pages=pages,
                previous=cp(60),collector=Mock(),clock=lambda:t(125))
    def test_missing_start(self):
        pages=primary_page([(11,-15,"start"),(12,10,"end"),(14,30,"end")],t(60))
        pairs,anomalies=primary.pair_recent(x.primary_messages(primary,pages))
        current={p["start_id"]:p for p in pairs}
        c=Mock(return_value=[page([signal(1,-5,"other"),signal(2,10,"end"),signal(3,20,"start"),signal(4,30,"end")])])
        un,proofs,_=x.apply_recovery(primary,current,anomalies,original_store=[],pages=pages,previous=cp(),
                                      collector=c,clock=lambda:t(65))
        self.assertEqual(un,[]);self.assertIn(-14,current)
        self.assertEqual(x.verify_extension(primary,row(pages,proofs,cp(),60),list(current.values()),read_at=t(65)),
                         {("missing_start",14)})
    def test_physical_healthy_c2_archive_does_not_query(self):
        import zipfile
        path=os.environ.get("RESERVE_REAL_C2_BUNDLE")
        if not path: self.skipTest("immutable archive supplied in CI")
        with zipfile.ZipFile(path) as z:
            p=json.loads(z.read("payload.json"))
            manifest=json.loads(z.read("manifest.json"))
            stored=json.loads(z.read("site_data/sevastopol_events.json"))
        from scripts.c6_history_freshness import verified_capture_sources
        checked=max(reserve.at(p["captured_at"]) for r in p["historical_source_receipts"].values() for p in r["pages"])+timedelta(seconds=30)
        witnesses=verified_capture_sources(p,manifest,read_at=checked)
        self.assertEqual(len(witnesses),23);self.assertTrue(all(w["full_receipt_verified"] for w in witnesses.values()))
        r=p["historical_source_receipts"]["sevastopol"]
        pairs,anomalies=primary.pair_recent(x.primary_messages(primary,r["pages"]))
        # Same-run accepted store has already applied manually reviewed corrections.
        current={q["start_id"]:q for q in stored["pairs"]}
        c=Mock(side_effect=AssertionError("healthy capture cannot query reserve"))
        un,proofs,status=x.apply_recovery(primary,current,stored["meta"]["recent_anomalies"],
          original_store=stored["pairs"],pages=r["pages"],previous=r["previous_checkpoint"],
          collector=c,clock=lambda:reserve.at(r["last_checked_at"])+timedelta(seconds=30))
        c.assert_not_called();self.assertEqual(proofs,[])
        self.assertEqual(list(current.values()),stored["pairs"])
if __name__=="__main__":unittest.main(verbosity=2)
