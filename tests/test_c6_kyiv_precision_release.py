"""Exercise the actual gate and local Git publisher. No remote service or credentials.
Only physical-proof inspection is mocked in the synthetic publisher fixture.
The separate real-source test checks actual collector bytes and source evidence.
"""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid5, NAMESPACE_URL
from scripts import c6_kyiv_precision_gate as g
from scripts import c6_neon_auto_git as auto
from scripts import c6_neon_git_candidate as candidate
from scripts import c6_neon_release_binding as release

def j(x):
    return json.dumps(x,ensure_ascii=False,sort_keys=True).encode()

def put(p,value):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(value if isinstance(value,bytes) else j(value))

def row(s,e,src):
    return {"start":"2026-11-01T"+s+"+02:00","end":"2026-11-01T"+e+"+02:00","source":src}

def muni(r,uid):
    return dict(uid=str(uid),CATUTTC="UA80000000000093317",type="Повітряна тривога",
                dateTimeStart=g.local(g.bounds(r))[0].isoformat(),dateTimeEnd=g.local(g.bounds(r))[1].isoformat())

def lineage(data):
    return [{"city_key":"kyiv","start_utc":g.bounds(r)[0].isoformat(),"end_utc":g.bounds(r)[1].isoformat(),
             "physical_uids":[str(uuid5(NAMESPACE_URL,str(g.bounds(r))))],
             "selection":"PINNED_GIT_SELECTION_EXACT_NEON_INTERVAL_NOT_SOURCE_RECEIPT"} for r in data]

def receipt(raw,before,c2,report):
    return {"schema":"kyiv-municipal-precision-v1","source_url":g.SOURCE_URL,"collector_blob":g.NEW_COLLECTOR,
            "source_bytes":len(raw),"source_sha256":g.digest(raw),"baseline_sha256":g.digest(before),
            "combined_sha256":g.digest(c2),"input_sha":report["c2_input_sha"],"workflow_sha":report["c2_workflow_sha"],
            "run_id":str(report["c2_run_id"]),"run_attempt":str(report["c2_run_attempt"])}

class GateTests(unittest.TestCase):
    def setUp(self):
        self.old=[row("08:00:17","09:00:41","official_json"),row("10:00:00","11:00:00","kyiv_digital_live")]
        self.new=[self.old[0],row("10:00:18","11:00:04","official_json")]
        self.report=dict(c2_input_sha="a"*40,c2_workflow_sha="b"*40,c2_run_id=111,c2_run_attempt=1)
    def args(self,old=None,new=None):
        old=self.old if old is None else old
        new=self.new if new is None else new
        b,c=j(old),j(new)
        raw=j([muni(r,i+1) for i,r in enumerate(new) if r["source"]=="official_json"])
        return dict(before=b,same_run=c,final=c,collector_blob=g.NEW_COLLECTOR,report=self.report,
                    raw=raw,receipt=receipt(raw,b,c,self.report),lineage=lineage(new))
    def check(self,args,reason):
        with self.assertRaisesRegex(g.Blocked,reason):
            g.validate(**args)
    def test_exact_upgrade(self):
        self.assertEqual(g.validate(**self.args())["upgraded"],1)
    def test_new_multi_url_collector_exact_precision(self):
        a=self.args()
        a["collector_blob"]=g.MULTI_URL_COLLECTOR_BLOB
        a["receipt"]["collector_blob"]=g.MULTI_URL_COLLECTOR_BLOB
        for url in (g.SOURCE_URL,g.ALTERNATE_SOURCE_URL):
            a["receipt"]["download_url"]=url
            self.assertEqual(g.validate(**a)["upgraded"],1)
        a["receipt"]["download_url"]="https://invalid.example/source"
        self.check(a,"RECEIPT_DOWNLOAD_URL")
        del a["receipt"]["download_url"]
        self.check(a,"RECEIPT_DOWNLOAD_URL")
        a["receipt"]["collector_blob"]=g.NEW_COLLECTOR
        self.check(a,"RECEIPT_IDENTITY")

    def test_new_multi_url_collector_fallback_preserves_history(self):
        a=self.args(new=self.old)
        a.update(collector_blob=g.MULTI_URL_COLLECTOR_BLOB,receipt=None,raw=None,lineage=None)
        self.assertFalse(g.validate(**a)["precision_verified"])

    def test_unchanged_and_fallback(self):
        a=self.args(new=self.old)
        a.update(receipt=None,raw=None,lineage=None)
        self.assertFalse(g.validate(**a)["precision_verified"])
    def test_later_minute_append(self):
        a=self.args(new=self.old+[row("12:00:00","13:00:00","kyiv_digital_live")])
        a.update(receipt=None,raw=None,lineage=None)
        self.assertEqual(g.validate(**a)["added"],1)
    def test_later_exact_append(self):
        a=self.args(new=self.new+[row("12:00:01","13:00:05","official_json")])
        self.assertEqual(g.validate(**a)["added"],1)
    def test_same_second_precision_upgrade(self):
        a=self.args(new=[self.old[0],dict(self.old[1],source="official_json")])
        self.assertEqual(g.validate(**a)["upgraded"],1)
    def test_exact_history_changed(self):
        self.check(self.args(new=[row("08:00:18","09:00:41","official_json"),self.new[1]]),"EXACT_HISTORY_CHANGED")
    def test_deleted(self):
        self.check(self.args(new=self.new[:1]),"MISSING_OR_AMBIGUOUS_SUCCESSOR")
    def test_ambiguous(self):
        self.check(self.args(new=self.new+[dict(self.new[1])]),"DUPLICATE_OR_NONPOSITIVE")
    def test_boundary_minute_changed(self):
        self.check(self.args(new=[self.new[0],row("10:01:18","11:00:04","official_json")]),"MISSING_OR_AMBIGUOUS_SUCCESSOR")
    def test_no_receipt(self):
        a=self.args(); a.update(receipt=None,raw=None)
        self.check(a,"SAME_RUN_EVIDENCE_MISSING")
    def test_stale_receipt(self):
        a=self.args(); a["receipt"]["run_id"]="110"
        self.check(a,"RECEIPT_RUN_MISMATCH")
    def test_tamper_raw(self):
        a=self.args(); a["raw"]+=b" "
        self.check(a,"RECEIPT_BYTES_MISMATCH")
    def test_wrong_baseline(self):
        a=self.args(); a["receipt"]["baseline_sha256"]="0"*64
        self.check(a,"RECEIPT_BYTES_MISMATCH")
    def test_wrong_collector(self):
        a=self.args(); a["collector_blob"]="f"*40
        self.check(a,"COLLECTOR_PIN")
    def test_old_cannot_correct(self):
        a=self.args(); a["collector_blob"]=g.OLD_COLLECTOR
        self.check(a,"LEGACY_INTERVAL_LOSS")
    def test_source_label_not_proof(self):
        a=self.args(); raw=j([muni(self.old[0],1)])
        a.update(raw=raw,receipt=receipt(raw,a["before"],a["same_run"],self.report))
        self.check(a,"MUNICIPAL_EXACT_WITNESS_MISSING")
    def test_wrong_lineage(self):
        a=self.args(); a["lineage"][1]["physical_uids"]=a["lineage"][0]["physical_uids"]
        self.check(a,"PHYSICAL_LINEAGE_AMBIGUOUS")
    def test_final_differs_from_c2(self):
        a=self.args(); a["final"]=j(self.old)
        self.check(a,"C2_FINAL_MEMBERSHIP_MISMATCH")
    def test_unreviewed_backfill(self):
        a=self.args(new=[row("06:00:01","07:00:02","official_json")]+self.new)
        self.check(a,"UNREVIEWED_HISTORICAL_ADDITION")
    def test_no_downgrade(self):
        self.check(self.args(old=self.new,new=self.old),"EXACT_HISTORY_CHANGED")

class PublisherTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.work=self.root/"work"; self.remote=self.root/"local-remote.git"
        self.delta=self.root/"delta"; self.prepared=self.root/"prepared"; self.proof=self.root/"proof"
        self.git(self.root,"init","--bare",str(self.remote))
        self.git(self.root,"init","-b","site-prod",str(self.work))
        self.git(self.work,"config","user.name","Offline test")
        self.git(self.work,"config","user.email","offline@example.invalid")
        self.git(self.work,"remote","add","origin",str(self.remote))
        self.old=[row("08:00:17","09:00:41","official_json"),row("10:00:00","11:00:00","kyiv_digital_live")]
        self.new=[self.old[0],row("10:00:18","11:00:04","official_json")]
        self.cities=["kyiv","sevastopol"]+["city_"+str(i) for i in range(21)]
        self.authority={"publication_allowed":False,"scope":"RESEARCH_CANDIDATE_NOT_CURRENT_DATA_CERTIFICATION",
                        "branch_id":auto.NEON_BRANCH,"historical_freshness":{"binding_sha256":"a"*64},
                        "dst_simulation":False,"source_fallback":False,"active_status":"UNKNOWN_UNCERTIFIED"}
        self.index={"schema":"verified-historical-daily-start-counts-v1","meta":{"source_ref":"neon:"+auto.NEON_BRANCH,
                    "source_dashboard_generated_at":"2026-11-30T12:00:00Z","verified_count":23,"expected_cities":23},
                    "cities":{k:{"status":"verified"} for k in self.cities}}
        self.dash={"meta":{"generated_at":"2026-11-30T12:00:00Z","publication_authority":self.authority},
                   "multicity_meta":{"production_city_keys":self.cities},"cities":{k:{} for k in self.cities},
                   "casualties":{},"casualties_by_city":{},"historical_daily_kpi":self.index}
    def git(self,path,*args):
        return subprocess.check_output(["git","-C",str(path),*args],stderr=subprocess.DEVNULL,text=True).strip()
    def setup_cycle(self,legacy=False,tamper=False):
        olddash=deepcopy(self.dash)
        olddash["meta"]["generated_at"]="2026-11-29T12:00:00Z"
        olddash["meta"]["publication_authority"]["scope"]=release.RELEASE_SCOPE
        put(self.work/candidate.FILES["dashboard_data.json"],olddash)
        put(self.work/g.COMBINED,self.old)
        put(self.work/"kyiv-air-alerts-grafana/scripts/update_data.py",b"fixture collector")
        for k in candidate.AUXILIARY: put(self.work/candidate.FILES[k],{})
        self.git(self.work,"add","."); self.git(self.work,"commit","-m","baseline")
        base=self.git(self.work,"rev-parse","HEAD")
        self.git(self.work,"push","-u","origin","site-prod")
        actual= self.old+[row("12:00:00","13:00:00","kyiv_digital_live")] if legacy else self.new
        values={"dashboard_data.json":self.dash,"site_derived.json":{"meta":{"publication_authority":self.authority}},
                "historical-daily-kpi.json":self.index,"alerts_combined.json":actual,
                "kyiv_threat_mix.json":{},"sevastopol_events.json":{}}
        hashes={}
        for n,p in candidate.FILES.items():
            target=self.prepared/"candidate"/p; put(target,values[n]); hashes[p]=g.digest(target.read_bytes())
        report={"state":candidate.STATE,"publication_allowed":False,"production_git_push_executed":False,
                "prepared_files":6,"neon_branch":auto.NEON_BRANCH,"files":hashes,"c2_input_sha":base,
                "c2_workflow_sha":"a"*40,"c2_run_id":234,"c2_run_attempt":1,"c2_bundle_sha256":"b"*64,
                "c2_corpus_sha256":"c"*64}
        put(self.prepared/"REPORT.json",report)
        put(self.proof/"verdict.json",{"c2_corpus_sha256":report["c2_corpus_sha256"],"neon_branch":auto.NEON_BRANCH})
        put(self.proof/"projection_lineage.json",lineage(actual))
        changes={g.COMBINED:j(actual),candidate.FILES["dashboard_data.json"]:j(self.dash)}
        if not legacy:
            raw=j([muni(r,i+1) for i,r in enumerate(actual)])
            rec=receipt(raw,(self.work/g.COMBINED).read_bytes(),changes[g.COMBINED],report)
            if tamper: rec["run_id"]="old"
            changes.update({g.RAW:raw,g.RECEIPT:j(rec)})
        for p,b in changes.items(): put(self.delta/"files"/p,b)
        put(self.delta/"manifest.json",{"schema":auto.SCHEMA,"input_sha":base,"workflow_sha":report["c2_workflow_sha"],
               "run_id":234,"run_attempt":1,"netlify_deployments_per_update":0,"git_publication_performed":False,
               "files":{p:g.digest(b) for p,b in changes.items()}})
        # Real Git/manifest/release/continuity flow, local bare remote only.
        # The synthetic fixture deliberately does not impersonate a real physical proof.
        original=auto.git
        def fixture_git(path,*args):
            if args==("rev-parse",base+":kyiv-air-alerts-grafana/scripts/update_data.py"):
                return g.OLD_COLLECTOR if legacy else g.NEW_COLLECTOR
            return original(path,*args)
        with patch.object(auto.proof_gate,"inspect",return_value={"status":"PASS_SCOPED_PROOF_NO_PUBLICATION"}),patch.object(auto,"git",side_effect=fixture_git):
            if tamper:
                with self.assertRaisesRegex(g.Blocked,"RECEIPT_RUN_MISMATCH"):
                    auto.publish(self.work,self.delta,self.prepared,self.proof,repository=auto.REPOSITORY,
                        workflow_sha=report["c2_workflow_sha"],run_id=234,run_attempt=1,enabled="true",zero_deploys="0")
                self.assertEqual(self.git(self.work,"rev-parse","HEAD"),base)
                self.assertEqual(auto.remote_head(self.work),base)
                self.assertEqual(self.git(self.work,"status","--porcelain"),"")
            else:
                result=auto.publish(self.work,self.delta,self.prepared,self.proof,repository=auto.REPOSITORY,
                        workflow_sha=report["c2_workflow_sha"],run_id=234,run_attempt=1,enabled="true",zero_deploys="0")
                self.assertEqual(result["status"],"GIT_ONLY_PUBLISHED")
                self.assertEqual(result["netlify_deployments_per_update"],0)
                self.assertEqual(auto.remote_head(self.work),result["commit"])
                self.assertEqual(self.git(self.work,"rev-parse","HEAD^"),base)
                self.assertEqual(g.rows((self.work/g.COMBINED).read_bytes()),g.rows(j(actual)))
                if not legacy: self.assertTrue((self.work/g.RAW).is_file())
    def test_local_publish_old(self):
        self.setup_cycle(legacy=True)
    def test_local_publish_upgrade(self):
        self.setup_cycle()
    def test_local_publish_fail_before_mutation(self):
        self.setup_cycle(tamper=True)

if __name__=="__main__":
    unittest.main()
