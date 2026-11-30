"""OFF-only replay of the actual C6 generator with the pinned 230 reviewed pairs.

Inputs are the successful C2 archive and successful municipal proof artifact.
Frozen B2 physical identities/relationships are reconstructed from their pinned
bundle; non-frozen rows get deterministic fixture UIDs. Prior CI separately
proved real scratch PostgreSQL writer/readback. This test is not a live DB,
source-freshness, release, or publication proof.
"""
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace
from uuid import uuid5, NAMESPACE_URL

ROOT=Path.cwd()
SITE=ROOT/"collector/kyiv-air-alerts-grafana"
READER=ROOT/"reader"
INTEGRATION=ROOT/"integration"
sys.path[:0]=[str(INTEGRATION/"scripts"),str(INTEGRATION),str(ROOT/"scripts")]
from c6_kyiv_precision_compat import patch_reader, REVIEWED, SOURCE_SHA256
from c6_pr93_generator_compat import git_blob
from scripts.c2_shadow_bundle import verify_archive
sys.path.insert(0,str(SITE/"scripts"))
from db_phase1_core import legacy_episode_id, CANONICALIZATION_VERSION, legacy_timestamp

UTC=timezone.utc
CLOCK=datetime.fromisoformat("2026-11-30T08:00:00+02:00")
BASE_BLOB="9ef952636dffb4c67abbffc73523b8f1f826cf31"
NAMES={"dashboard_data.json","site_derived.json","alerts_combined.json",
       "historical-daily-kpi.json","kyiv_threat_mix.json","sevastopol_events.json"}

def load(p):
    return json.loads(p.read_bytes())

def write(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+"\n")

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def dt(v):
    d=datetime.fromisoformat(v.replace("Z","+00:00"))
    assert d.tzinfo is not None
    return d.astimezone(UTC)

def pair(s,e):
    return dt(s),dt(e)

def token(r):
    return pair(r["start"],r["end"])

def raw_token(r):
    return pair(r["start_at"],r["end_at"])

def elapsed(rows):
    return sum((e-s).total_seconds() for s,e in rows)

def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

def blocked(fn,reason):
    try:
        fn()
    except Exception as e:
        assert reason in str(e),(reason,str(e))
    else:
        raise AssertionError("expected block: "+reason)

def no_net(*args,**kwargs):
    raise AssertionError("source network forbidden in replay")

def main():
    baseline_file=ROOT/"baseline/kyiv-air-alerts-grafana/data/alerts_combined.json"
    assert git_blob(baseline_file.read_bytes())==BASE_BLOB
    baseline=load(baseline_file)
    proof=load(ROOT/"precision-proof/kyiv-proof.json")
    assert proof["source_sha256"]==SOURCE_SHA256 and proof["publication_allowed"] is False
    assert proof["matched"]==230 and proof["baseline_count"]==proof["candidate_count"]==len(baseline)==2966
    assert proof["signed_seconds"]==-427
    replacements={pair(p["old_start"],p["old_end"]):p for p in proof["pairs"]}
    assert len(replacements)==230
    after=[]
    for row in baseline:
        t=token(row)
        if t not in replacements:
            after.append(row)
            continue
        p=replacements[t]
        target=pair(p["new_start"],p["new_end"])
        assert row["source"]=="kyiv_digital_live"
        assert t==tuple(d.replace(second=0,microsecond=0) for d in target)
        after.append({"start":p["new_start"],"end":p["new_end"],"source":"official_json"})
    assert len(after)==len({token(r) for r in after})==2966
    assert all(a[1]<=b[0] for a,b in zip(map(token,after),list(map(token,after))[1:]))
    assert elapsed(map(token,after))-elapsed(map(token,baseline))==-427
    for uid,os,oe,ns,ne,mid in REVIEWED:
        r=replacements[pair(os,oe)]
        assert pair(r["new_start"],r["new_end"])==pair(ns,ne) and r["municipal_uid"]==mid

    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        archive=ROOT/"archived-c2/c2-shadow-inputs.zip"
        archived=work/"verified"
        manifest=verify_archive(archive,(ROOT/"archived-c2/c2-shadow-inputs.zip.sha256").read_text().split()[0],
              destination=archived,run_id="46302821430",workflow_sha="05f6376f90b10c74af7e0819dffee6d50be4c718")
        payload=load(archived/"payload.json")
        reference=load(archived/"site_data/dashboard_data.json")
        keys=reference["multicity_meta"]["production_city_keys"]
        assert len(keys)==len(set(keys))==23
        corpus={"canonicalization_version":payload["canonicalization_version"],"production_city_keys":keys,
                "episodes":[r for k in keys for r in payload["cities"][k]["episodes"]]}
        assert hashlib.sha256(json.dumps(corpus,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()==manifest["corpus_sha256"]
        asset_dir=READER/"scripts/neon_shadow_c6_assets"
        bundle=load(asset_dir/"frozen_october_382_198_bundle.json")
        hidden={r["live_uid"] for r in bundle["display_overrides"]}
        frozen_visible={token(r):r["uid"] for r in bundle["source_rows"] if r["uid"] not in hidden}
        assert len(hidden)==184 and len(frozen_visible)==198
        assert set(frozen_visible)<={token(r) for r in baseline}
        def physical(city,s,e,uid=None):
            legacy=legacy_episode_id(city,s,e)
            return {"uid":uid or str(uuid5(NAMESPACE_URL,"kyiv-precision-fixture/"+legacy)),
                    "episode_uid":uid or str(uuid5(NAMESPACE_URL,"kyiv-precision-fixture/"+legacy)),
                    "legacy_episode_id":legacy,"city_key":city,"alert_type":"AIR","episode_state":"closed",
                    "canonicalization_version":CANONICALIZATION_VERSION,"start_at":legacy_timestamp(s),
                    "end_at":legacy_timestamp(e),"created_at":CLOCK.isoformat(),"updated_at":CLOCK.isoformat()}
        other=[physical(k,*raw_token(r)) for k in keys if k!="kyiv" for r in payload["cities"][k]["episodes"]]
        def current(rows):
            kyiv=[physical("kyiv",*token(r),uid=frozen_visible.get(token(r))) for r in rows]
            return sorted(other+kyiv,key=lambda r:(r["city_key"],dt(r["start_at"]),r["uid"]))
        old=current(baseline); new=current(after)
        assert len(old)==len(new)==35404
        old_ids={r["uid"] for r in old}
        new_ids={r["uid"] for r in new}
        assert len(old_ids-new_ids)==len(new_ids-old_ids)==230
        historical=[physical("kyiv",*token(r),uid=r["uid"]) for r in bundle["source_rows"]]
        relations=bundle["expected_relationships"]
        all_rows={r["uid"]:r for r in old+new+historical}
        for r in historical:
            assert raw_token(r)==raw_token(all_rows[r["uid"]])
        snap={"meta":{"read_at":CLOCK.isoformat(),"offline_reconstructed_fixture":True},
              "episodes":list(all_rows.values()),"classifications":relations["classifications_rows"],
              "source_links":relations["source_link_rows"],"events":relations["event_rows"],
              "observations":[],"checkpoints":[],"runs":[]}
        assert len(snap["episodes"])==35404+230+184
        # Real generator bytes, all accepted asset hashes and allowlist checked.
        generator_path=READER/"scripts/neon_json_shadow_generator.py"
        raw=generator_path.read_bytes()
        parser=(SITE/"scripts/add_sevastopol_exact.py").read_bytes()
        bridge=(SITE/"scripts/apply_ukrainealarm_bridge.py").read_bytes()
        collector=(SITE/"scripts/update_data.py").read_bytes()
        patched=patch_reader(raw,parser,bridge,collector)
        blocked(lambda:patch_reader(raw+b"\n",parser,bridge,collector),"PINNED_GENERATOR_BLOB_MISMATCH")
        blocked(lambda:patch_reader(raw,parser,bridge,collector+b"\n"),"KYIV_COLLECTOR_PIN_MISMATCH")
        generator_path.write_bytes(patched)
        gen=module(generator_path,"kyiv_precision_test_generator")
        # The published C2 archive supplies all five reference JSON inputs.
        site=work/"site"
        shutil.copytree(SITE/"scripts",site/"scripts")
        shutil.copytree(archived/"site_data",site/"data")
        args=SimpleNamespace(site=site,branch_id="offline-precision-fixture",input_sha="0b795d89cf31c1b8e12ffec04a6cb0a41c26b8c7",
                             generated_at=CLOCK.isoformat())
        adapter,b2,verified_bundle=gen.prepare(args,work/"prepare")
        assert verified_bundle==bundle
        old_sel=gen.frozen_b2_display_selection(snap,old,bundle,b2,baseline)
        new_sel=gen.frozen_b2_display_selection(snap,new,bundle,b2,after)
        assert old_sel["display_alerts"]==new_sel["display_alerts"]
        assert old_sel["classification_relationships"]==new_sel["classification_relationships"]
        assert len(old_sel["municipal_precision_supersessions"])==0
        assert len(new_sel["municipal_precision_supersessions"])==14
        assert len(new_sel["current_display_alerts"])==198
        assert all(r["relationship_rebinds"]==0 for r in new_sel["municipal_precision_supersessions"])
        review_uid=REVIEWED[0][0]
        missing=[r for r in snap["episodes"] if r["uid"]!=review_uid]
        blocked(lambda:gen.frozen_b2_display_selection(dict(snap,episodes=missing),new,bundle,b2,after),
                "FROZEN_B2_EVIDENCE_PARENTS_MISSING")
        blocked(lambda:gen.frozen_b2_display_selection(snap,new,bundle,b2,baseline),
                "KYIV_PRECISION_SAME_RUN_GIT_SELECTION_MISMATCH")
        both=new+[r for r in old if r["uid"]==review_uid]
        blocked(lambda:gen.frozen_b2_display_selection(snap,both,bundle,b2,after),
                "KYIV_PRECISION_BOTH_OR_AMBIGUOUS_VERSIONS")
        blocked(lambda:gen.frozen_b2_display_selection(dict(snap,observations=[{"parent_uid":review_uid}]),new,bundle,b2,after),
                "KYIV_PRECISION_TARGET_OR_RELATIONSHIP_BLOCKED")
        target=pair(REVIEWED[0][3],REVIEWED[0][4])
        duplicate=new+[physical("kyiv",*target,uid=str(uuid5(NAMESPACE_URL,"ambiguous")))]
        blocked(lambda:gen.frozen_b2_display_selection(snap,duplicate,bundle,b2,after),
                "KYIV_PRECISION_TARGET_OR_RELATIONSHIP_BLOCKED")
        # Both projections use identical historical inputs, source clocks and build time.
        cities={k:{"source_captured_at_utc":None} for k in keys}
        outputs={}
        for label,rows,canonical in (("before",baseline,old),("after",after,new)):
            write(site/"data/alerts_combined.json",rows)
            out=work/label
            out.mkdir()
            report=gen.generate(args,out,adapter,b2,bundle,snap,canonical,[],cities)
            assert report["cities"]==23 and report["candidate_files"]==6
            candidate=out/"candidate"
            assert {p.name for p in candidate.iterdir()}==NAMES
            assert {p.name:sha(p) for p in candidate.iterdir()}==report["candidate_sha256"]
            assert len(report["selected_display_intervals"])==23
            assert {token(r) for r in load(candidate/"alerts_combined.json")}=={token(r) for r in rows}
            assert report["selected_display_intervals"]["kyiv"]==2966
            lineage=load(out/"projection_lineage.json")
            assert len({tuple(r["physical_uids"]) for r in lineage if r["city_key"]=="kyiv"})==2966
            assert all(len(r["physical_uids"])==1 for r in lineage if r["city_key"]=="kyiv")
            outputs[label]=(report,candidate,lineage)
        b,bc,bl=outputs["before"]; a,ac,al=outputs["after"]
        assert b["selected_display_intervals"]==a["selected_display_intervals"]
        assert [r for r in bl if r["city_key"]!="kyiv"]==[r for r in al if r["city_key"]!="kyiv"]
        bd=load(bc/"dashboard_data.json"); ad=load(ac/"dashboard_data.json")
        assert all(bd["cities"][k]==ad["cities"][k] for k in keys if k!="kyiv")
        for name in ("kyiv_threat_mix.json","sevastopol_events.json"):
            assert sha(bc/name)==sha(ac/name)==sha(archived/"site_data"/name)
        dest=ROOT/"kyiv-six-json-proof"
        dest.mkdir()
        shutil.copytree(ac,dest/"candidate")
        shutil.copyfile(work/"after/kyiv_selection.json",dest/"kyiv_selection.json")
        shutil.copyfile(work/"after/projection_lineage.json",dest/"projection_lineage.json")
        result={"publication_allowed":False,"reader":"PASS","negative_cases":7,
                "old_frozen_parents":382,"frozen_display":198,"upgraded_frozen":14,
                "classifications_unchanged":len(relations["classifications_rows"]),
                "source_links_unchanged":len(relations["source_link_rows"]),
                "cities":23,"other_22_city_dashboard_and_lineage_unchanged":True,
                "kyiv_count":2966,"kyiv_exact_upgrades":230,"kyiv_delta_seconds":-427,
                "candidate_files":a["candidate_sha256"],"source_sha256":SOURCE_SHA256,
                "generator_sha256":hashlib.sha256(patched).hexdigest(),
                "scope":"OFFLINE_GENERATOR_REPLAY; archived C2 plus reviewed source proof and reconstructed B2 snapshot; not physical Neon or live freshness/publication"}
        write(dest/"verdict.json",result)
        print(json.dumps(result,sort_keys=True))

if __name__=="__main__":
    import socket
    import requests
    from unittest.mock import patch
    with patch.object(requests.sessions.Session,"request",no_net),patch.object(socket.socket,"connect",no_net):
        main()
