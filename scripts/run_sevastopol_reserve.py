"""Adapter for the existing C2 primary collector; provisional evidence only.

Does not change or mask a primary failure. No reserve request on healthy primary
or a genuine open-start; never writes corrections, checkpoints, or NeoN data.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys
from datetime import datetime, timezone

import sevastopol_reserve as reserve


def run(primary, output, *, fetch_errors, recover=reserve.recover, clock=None):
    now=clock or (lambda:datetime.now(timezone.utc))
    outfile=Path(output)
    if outfile.exists():
        raise ValueError("DIAGNOSTIC_ALREADY_EXISTS")
    def save(report):
        outfile.parent.mkdir(parents=True,exist_ok=True)
        outfile.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
        return report
    # Disabled or unbootstrapped primary capture preserves old collector behavior.
    if not primary.history_capture.enabled():
        primary.main()
        return save({"status":"CAPTURE_DISABLED_NO_RESERVE_REQUEST","publication_allowed":False})
    try:
        # Read pre-poll checkpoint, not the one the collector may advance.
        previous=json.loads(primary.history_capture.CHECKPOINTS.read_text()).get(primary.CITY_KEY)
        before=reserve.at(previous["last_checked_at"])
    except (OSError,ValueError,TypeError,KeyError):
        primary.main()
        return save({"status":"NO_PRIMARY_CHECKPOINT_NO_RESERVE_REQUEST","publication_allowed":False})
    captured={}
    original=primary.fetch_recent_messages
    def track():
        try:
            messages,meta=original()
        except fetch_errors:
            captured["fetch_failed"]=True
            raise
        captured["pages"]=list(meta.get("_capture_pages",[]))
        return messages,meta

    def fallback(state,anomalies,pairs,checked):
        return save(recover(primary_state=state,anomalies=anomalies,pairs=pairs,
                            previous=before,checked=checked))

    primary.fetch_recent_messages=track
    try:
        try:
            primary.main()
        except fetch_errors:
            if captured.get("fetch_failed"):
                # The existing failure semantics remain unchanged.
                fallback("fetch_failed",[],[],now())
            raise
        pages=captured.get("pages",[])
        store=json.loads(primary.EVENTS_FILE.read_text())
        anomalies=store["meta"]["recent_anomalies"]
        pairs=store["pairs"]
        verified=primary.source_capture_reaches_checkpoint(pages,previous)
        checked=reserve.at(pages[0]["captured_at"]) if pages else now()
        return fallback("verified" if verified else "continuity_failed",anomalies,pairs,checked)
    finally:
        primary.fetch_recent_messages=original


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--site",required=True,type=Path)
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args()
    # Existing collector and existing installed dependencies, not an external clone.
    sys.path.insert(0,str(args.site.resolve()/"scripts"))
    import requests
    import add_sevastopol_exact as primary
    report=run(primary,args.output,fetch_errors=(requests.exceptions.RequestException,))
    print("Sevastopol reserve:",report["status"])

if __name__=="__main__":
    main()
