"""Actual current municipal source and evidence-producing collector; no live writes.
Replay archived Kyiv Digital HTML against the immutable Dec 1 baseline.
Physical lineage in this test is a fixture; full physical proof remains a live gate.
"""
from pathlib import Path
import base64
import hashlib
import json
import os
import sys
import tempfile
from unittest.mock import patch
from uuid import uuid5,NAMESPACE_URL
import requests
from scripts import c6_kyiv_precision_gate as gate
from scripts import c6_kyiv_precision_compat as compat
from scripts.c2_shadow_bundle import verify_archive

ROOT=Path.cwd()
SITE=ROOT/"collector/kyiv-air-alerts-grafana"
sys.path.insert(0,str(SITE/"scripts"))
import update_data as u

def main():
    baseline=(SITE/"data/alerts_combined.json").read_bytes()
    assert compat.git_blob(baseline)=="15ca5dea68524887037166b0ab7d88d33467efbd"
    script=(SITE/"scripts/update_data.py").read_bytes()
    assert compat.git_blob(script)==gate.NEW_COLLECTOR
    reader=(ROOT/"reader/scripts/neon_json_shadow_generator.py").read_bytes()
    parser=(SITE/"scripts/add_sevastopol_exact.py").read_bytes()
    bridge=(SITE/"scripts/apply_ukrainealarm_bridge.py").read_bytes()
    old=(ROOT/"old-site/kyiv-air-alerts-grafana/scripts/update_data.py").read_bytes()
    for blob in (old,script):
        patched=compat.patch_reader(reader,parser,bridge,blob)
        compile(patched,"reader.py","exec")
        print("PIN_PASS "+compat.git_blob(blob)+" "+hashlib.sha256(patched).hexdigest())
    raw=u.fetch_municipal_snapshot(u.http_session())
    report={"c2_input_sha":"0ea3df8b5f8a22cec43fdc0e579c89d715ace1d6","c2_workflow_sha":os.environ["GITHUB_SHA"],
            "c2_run_id":int(os.environ["GITHUB_RUN_ID"]),"c2_run_attempt":int(os.environ["GITHUB_RUN_ATTEMPT"])}
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        archived=root/"archive"
        z=ROOT/"c2-latest/c2-shadow-inputs.zip"
        verify_archive(z,(ROOT/"c2-latest/c2-shadow-inputs.zip.sha256").read_text().split()[0],
                       destination=archived,run_id="46601227574",workflow_sha="7c5f5aedf099e3398e6768a8fce3ddfd7ae6077f")
        payload=json.loads((archived/"payload.json").read_bytes())
        live=base64.b64decode(payload["historical_source_receipts"]["kyiv"]["pages"][0]["body_base64"],validate=True)
        data=root/"data"; data.mkdir()
        (data/"alerts_combined.json").write_bytes(baseline)
        class Session:
            def get(self,url,**kwargs):
                assert url==u.LIVE_HISTORY_URL
                r=requests.Response();r.status_code=200;r.url=url;r._content=live;r.encoding="utf-8";return r
        env={"PHASE1_INPUT_SHA":report["c2_input_sha"],"GITHUB_SHA":report["c2_workflow_sha"],
             "GITHUB_RUN_ID":str(report["c2_run_id"]),"GITHUB_RUN_ATTEMPT":str(report["c2_run_attempt"]),
             "MULTICITY_CANONICAL_PAYLOAD_PATH":"","C2_HISTORY_CAPTURE_ENABLED":"false"}
        with patch.dict(os.environ,env),patch.object(u,"DATA_DIR",data),patch.object(u,"http_session",return_value=Session()),patch.object(u,"fetch_municipal_snapshot",return_value=raw):
            u.main()
        c2=(data/"alerts_combined.json").read_bytes()
        rec=json.loads((data/"kyiv_municipal_precision_receipt.json").read_bytes())
        assert (data/"kyiv_municipal_source.json").read_bytes()==raw
        rows=json.loads(c2)
        lineage=[{"city_key":"kyiv","start_utc":gate.bounds(r)[0].isoformat(),"end_utc":gate.bounds(r)[1].isoformat(),
                  "physical_uids":[str(uuid5(NAMESPACE_URL,str(gate.bounds(r))))],
                  "selection":"PINNED_GIT_SELECTION_EXACT_NEON_INTERVAL_NOT_SOURCE_RECEIPT"} for r in rows]
        result=gate.validate(baseline,c2,c2,collector_blob=gate.NEW_COLLECTOR,report=report,receipt=rec,raw=raw,lineage=lineage)
        assert result["upgraded"]>=230 and result["precision_verified"]
        result.update({"baseline":len(json.loads(baseline)),"candidate":len(rows),"source_count":len(json.loads(raw)),
                       "scope":"real collector+source+receipt; fixture lineage; no physical or production publication"})
        (ROOT/"kyiv-release-source-proof.json").write_text(json.dumps(result,indent=2))
        print(json.dumps(result,sort_keys=True))
if __name__=="__main__":
    main()
