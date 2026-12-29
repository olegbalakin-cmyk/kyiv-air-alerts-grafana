"""Install the reserve hook for this C2 invocation only; no source parser drift.

A failed or ambiguous primary/secondary capture exits before the writer step.
No reserved candidate is accepted unless independently replayable with provenance.
"""
from __future__ import annotations
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
import os
import sys
import sevastopol_reserve as reserve
import sevastopol_reserve_integration as integration


def run(primary, output, *, fetch_errors, collector=reserve.collect, clock=None):
    now=clock or (lambda:datetime.now(timezone.utc))
    out=Path(output)
    def report(status,**details):
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_text(json.dumps({"status":status,**details},ensure_ascii=False,indent=2)+"\n")
    if not primary.history_capture.enabled():
        primary.main()
        report("CAPTURE_DISABLED_NO_RESERVE_REQUEST")
        return
    try:
        previous=json.loads(primary.history_capture.CHECKPOINTS.read_text())[primary.CITY_KEY]
        reserve.at(previous["last_checked_at"])
    except (OSError,ValueError,TypeError,KeyError):
        primary.main()
        report("NO_PRIMARY_CHECKPOINT_NO_RESERVE_REQUEST")
        return
    old=json.loads(primary.EVENTS_FILE.read_text())["pairs"] if primary.EVENTS_FILE.exists() else []
    tracker={}
    fetch=primary.fetch_recent_messages
    correct=primary.apply_corrections
    record=primary.history_capture.record

    def track():
        try:
            messages,meta=fetch()
        except fetch_errors:
            result=reserve.recover(primary_state="fetch_failed",anomalies=[],pairs=[],
                                   previous=previous["last_checked_at"],checked=now(),collector=collector,clock=now)
            report(result["status"],publication_allowed=False,source_pages=result["pages"])
            raise
        tracker["pages"]=list(meta.get("_capture_pages",[]))
        return messages,meta

    def repair(current,anomalies):
        applied,unresolved=correct(current,anomalies)
        pages=tracker.get("pages",[])
        if not primary.source_capture_reaches_checkpoint(pages,previous):
            result=reserve.recover(primary_state="continuity_failed",anomalies=unresolved,pairs=list(current.values()),
                                   previous=previous["last_checked_at"],checked=now(),collector=collector,clock=now)
            report(result["status"],publication_allowed=False,source_pages=result["pages"])
            raise ValueError("RESERVE_PRIMARY_CONTINUITY_UNPROVEN")
        unresolved,proofs,status=integration.apply_recovery(primary,current,unresolved,original_store=old,
                    pages=pages,previous=previous,collector=collector,clock=now)
        tracker["proofs"]=proofs
        report("ANCHORED_REPAIR_STAGED" if proofs else status,repair_count=len(proofs),publication_allowed=False)
        return applied,unresolved

    def bind(city,source,identity,pages,completed,**kwargs):
        row=record(city,source,identity,pages,completed,**kwargs)
        proofs=tracker.get("proofs",[])
        if not proofs: return row
        integration.require(row and row["continuity_verified"],"RESERVE_PRIMARY_RECEIPT_BLOCKED")
        extension={"schema":integration.SCHEMA,"proofs":proofs}
        row["sevastopol_reserve"]=extension
        row["sevastopol_reserve_sha256"]=integration.digest(extension)
        path=Path(os.environ["MULTICITY_CANONICAL_PAYLOAD_PATH"])
        obj=json.loads(path.read_text())
        stored=json.loads(primary.EVENTS_FILE.read_text())["pairs"]
        corpus=obj["cities"]["sevastopol"]["episodes"]
        integration.verify_extension(primary,row,corpus,read_at=now(),stored=stored)
        obj["historical_source_receipts"][city]=row
        path.write_text(json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
        report("ANCHORED_REPAIR_C2_REPLAY_PASS",repair_count=len(proofs),publication_allowed=False)
        return row

    primary.fetch_recent_messages=track
    primary.apply_corrections=repair
    primary.history_capture.record=bind
    try:
        primary.main()
    except Exception:
        if not out.exists(): report("PRIMARY_OR_RESERVE_BLOCKED",publication_allowed=False)
        raise
    finally:
        primary.fetch_recent_messages=fetch
        primary.apply_corrections=correct
        primary.history_capture.record=record


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--site",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    sys.path.insert(0,str(a.site.resolve()/"scripts"))
    import requests
    import add_sevastopol_exact as primary
    run(primary,a.output,fetch_errors=(requests.exceptions.RequestException,))
if __name__=="__main__": main()
