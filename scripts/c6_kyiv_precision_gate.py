"""Issue #267: fail-closed, same-run Kyiv historical precision publication guard.
No network, DB, Git writes or publication. Existing C6 physical proof and SHA
validation remain mandatory; this adds a narrowly scoped continuity exception.
"""
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
from collections import defaultdict
import hashlib
import json
import re
from .c6_kyiv_precision_compat import REVIEWED, MULTI_URL_COLLECTOR_BLOB

OLD_COLLECTOR = "45d4c3b656b91f927dc519cffdbd09f09ed00392"
NEW_COLLECTOR = "1bbee82e2c15c011a3bb0f3ac7574bda551daa73"
PRECISION_COLLECTORS = (NEW_COLLECTOR, MULTI_URL_COLLECTOR_BLOB)
PREFIX = "kyiv-air-alerts-grafana/data/"
COMBINED = PREFIX + "alerts_combined.json"
RAW = PREFIX + "kyiv_municipal_source.json"
RECEIPT = PREFIX + "kyiv_municipal_precision_receipt.json"
SOURCE_URL = ("https://data.kyivcity.gov.ua/dataset/"
              "statystyka-povitrianykh-tryvoh-u-misti-kyievi/"
              "resource/5e4fb8a8-f0c8-4a12-885f-192d1f0dba75/data/download")
ALTERNATE_SOURCE_URL = ("https://data.kyivcity.gov.ua/dataset/bb0f27d3-00e2-414a-9d6e-a8b6633f8a2a/"
                        "resource/5e4fb8a8-f0c8-4a12-885f-192d1f0dba75/download/airalerts.json")
TZ = ZoneInfo("Europe/Kyiv")
UTC = timezone.utc

class Blocked(ValueError):
    pass

def require(ok, reason):
    if not ok:
        raise Blocked("KYIV_PRECISION_" + reason)

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def at(value):
    try:
        require(isinstance(value,str), "TIMESTAMP")
        dt = datetime.fromisoformat(value.replace("Z","+00:00"))
        require(dt.tzinfo is not None, "NAIVE")
        return dt.astimezone(UTC)
    except (ValueError,TypeError) as exc:
        raise Blocked("KYIV_PRECISION_TIMESTAMP") from exc

def bounds(r, fields=("start","end")):
    return tuple(at(r[k]) for k in fields)

def bucket(t):
    return tuple(x.replace(second=0,microsecond=0) for x in t)

def local(t):
    return tuple(x.astimezone(TZ).replace(tzinfo=None) for x in t)

def rows(raw):
    data=json.loads(raw)
    require(isinstance(data,list) and bool(data), "EMPTY_HISTORY")
    result={}
    for r in data:
        require(isinstance(r,dict) and r.get("source") in ("official_json","kyiv_digital_live"),"SOURCE_LABEL")
        t=bounds(r)
        require(t[0]<t[1] and t not in result,"DUPLICATE_OR_NONPOSITIVE")
        if r["source"]=="kyiv_digital_live":
            require(t==bucket(t),"MINUTE_FALLBACK_NOT_ALIGNED")
        result[t]=r["source"]
    ordered=sorted(result)
    require(all(a[1]<=b[0] for a,b in zip(ordered,ordered[1:])),"OVERLAP")
    return result

def validate_receipt(receipt, raw, before, same_run, report, collector_blob=NEW_COLLECTOR):
    require(isinstance(receipt,dict) and receipt.get("schema")=="kyiv-municipal-precision-v1"
            and receipt.get("source_url")==SOURCE_URL and receipt.get("collector_blob")==collector_blob and collector_blob in PRECISION_COLLECTORS,
            "RECEIPT_IDENTITY")
    if collector_blob == MULTI_URL_COLLECTOR_BLOB:
        require(receipt.get("download_url") in (SOURCE_URL, ALTERNATE_SOURCE_URL), "RECEIPT_DOWNLOAD_URL")
    require(receipt.get("input_sha")==report["c2_input_sha"]
            and receipt.get("workflow_sha")==report["c2_workflow_sha"]
            and receipt.get("run_id")==str(report["c2_run_id"])
            and receipt.get("run_attempt")==str(report["c2_run_attempt"]), "RECEIPT_RUN_MISMATCH")
    require(0<len(raw)<=5_000_000 and receipt.get("source_bytes")==len(raw)
            and receipt.get("source_sha256")==digest(raw)
            and receipt.get("baseline_sha256")==digest(before)
            and receipt.get("combined_sha256")==digest(same_run), "RECEIPT_BYTES_MISMATCH")
    data=json.loads(raw)
    require(isinstance(data,list) and bool(data),"RAW_FORMAT")
    seen=set(); index={}
    for r in data:
        require(isinstance(r,dict) and r.get("CATUTTC")=="UA80000000000093317"
                and r.get("type")=="Повітряна тривога","RAW_SCOPE")
        uid=r.get("uid")
        require(isinstance(uid,str) and uid.isdigit() and uid not in seen,"RAW_UID")
        seen.add(uid)
        pair=(r.get("dateTimeStart"),r.get("dateTimeEnd"))
        require(all(isinstance(v,str) and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?",v) for v in pair),"RAW_TIMESTAMP")
        t=tuple(datetime.fromisoformat(v) for v in pair)
        require(t[0]<t[1] and t not in index,"RAW_DUPLICATE_OR_NONPOSITIVE")
        index[t]=uid
    return index

def validate(before, same_run, final, *, collector_blob, report, receipt=None, raw=None, lineage=None):
    """Check complete membership, not just counts; only raw-backed exact successors."""
    require(collector_blob in (OLD_COLLECTOR,*PRECISION_COLLECTORS),"COLLECTOR_PIN")
    old=rows(before); c2=rows(same_run); new=rows(final)
    require(c2==new,"C2_FINAL_MEMBERSHIP_MISMATCH")
    by_bucket=defaultdict(list)
    for t in new:
        by_bucket[bucket(t)].append(t)
    selected=set(); upgrades=[]
    for t,source in old.items():
        if source=="official_json":
            require(new.get(t)==source,"EXACT_HISTORY_CHANGED")
            selected.add(t)
            continue
        if new.get(t)==source:
            selected.add(t)
            continue
        require(collector_blob in PRECISION_COLLECTORS,"LEGACY_INTERVAL_LOSS")
        matches=by_bucket[bucket(t)]
        require(len(matches)==1 and new[matches[0]]=="official_json","MISSING_OR_AMBIGUOUS_SUCCESSOR")
        target=matches[0]
        require(target==t or target not in old,"REUSED_OLD_INTERVAL")
        require(target not in selected,"SUCCESSOR_REUSED")
        selected.add(target)
        upgrades.append((t,target))
    require(len(selected)==len(old),"OLD_MEMBERSHIP_LOSS")
    additions=set(new)-selected
    last_start=max(t[0] for t in old)
    require(all(t[0]>last_start for t in additions),"UNREVIEWED_HISTORICAL_ADDITION")
    exact_needed={target for _,target in upgrades}|{t for t in additions if new[t]=="official_json"}
    if collector_blob==OLD_COLLECTOR:
        require(not upgrades,"LEGACY_INTERVAL_LOSS")
        return {"upgraded":0,"added":len(additions),"precision_verified":False}
    # A no-change or fallback cycle needs no current municipal receipt. Never use
    # an earlier receipt to authorize a correction in a new cycle.
    if not exact_needed:
        return {"upgraded":0,"added":len(additions),"precision_verified":False}
    require(receipt is not None and raw is not None,"SAME_RUN_EVIDENCE_MISSING")
    source=validate_receipt(receipt,raw,before,same_run,report,collector_blob)
    require(all(local(t) in source for t,s in old.items() if s=="official_json"),"RAW_EXACT_PREFIX_LOST")
    witnesses={}
    for t in exact_needed:
        require(local(t) in source,"MUNICIPAL_EXACT_WITNESS_MISSING")
        for utc in t:
            d=utc.astimezone(TZ).replace(tzinfo=None)
            candidates={d.replace(tzinfo=TZ,fold=f).astimezone(UTC) for f in (0,1)}
            valid={v for v in candidates if v.astimezone(TZ).replace(tzinfo=None)==d}
            require(valid=={utc},"AMBIGUOUS_LOCAL_WITNESS")
        witnesses[t]=source[local(t)]
    require(len(set(witnesses.values()))==len(witnesses),"MUNICIPAL_UID_REUSED")
    reviewed={ (at(os),at(oe)): ((at(ns),at(ne)),mid)
              for _,os,oe,ns,ne,mid in REVIEWED }
    for previous,target in upgrades:
        if previous in reviewed:
            require(reviewed[previous]==(target,witnesses[target]),
                    "FROZEN_MUNICIPAL_WITNESS_CHANGED")
    require(isinstance(lineage,list),"PHYSICAL_LINEAGE_MISSING")
    observed={}
    physical=set()
    for r in lineage:
        if r.get("city_key")!="kyiv":
            continue
        t=bounds(r,("start_utc","end_utc"))
        ids=r.get("physical_uids")
        require(isinstance(ids,list) and len(ids)==1 and isinstance(ids[0],str)
                and ids[0] not in physical and t not in observed,"PHYSICAL_LINEAGE_AMBIGUOUS")
        physical.add(ids[0]); observed[t]=r
    require(set(observed)==set(new),"PHYSICAL_LINEAGE_MEMBERSHIP")
    require(all(observed[t].get("selection")=="PINNED_GIT_SELECTION_EXACT_NEON_INTERVAL_NOT_SOURCE_RECEIPT"
                for t in exact_needed),"PHYSICAL_SUCCESSOR_NOT_SELECTED")
    return {"upgraded":len(upgrades),"added":len(additions),"precision_verified":True,
            "municipal_sha256":receipt["source_sha256"]}

def verify_files(checkout, delta, final_data, proof, hashes, report, collector_blob):
    checkout,delta,final_data,proof=map(Path,(checkout,delta,final_data,proof))
    def same_run(path):
        return (delta/"files"/path if path in hashes else checkout/path).read_bytes()
    before=(checkout/COMBINED).read_bytes()
    c2=same_run(COMBINED)
    final=(final_data/COMBINED).read_bytes()
    # Preserve the existing publisher behavior for the still-live old collector.
    # Its reader/writer guards remain unchanged; don't require a new receipt.
    if collector_blob==OLD_COLLECTOR:
        def tokens(b):
            return {(r["start"],r["end"]) for r in json.loads(b)}
        require(bool(tokens(before)) and tokens(before)<=tokens(final)
                and tokens(c2)<=tokens(final),"LEGACY_INTERVAL_LOSS")
        return {"precision_verified":False,"legacy":True}
    require(collector_blob in PRECISION_COLLECTORS,"COLLECTOR_PIN")
    receipt=raw=None
    if RECEIPT in hashes:
        receipt=json.loads(same_run(RECEIPT))
        raw=same_run(RAW)
    return validate(before,c2,final,collector_blob=collector_blob,report=report,
                    receipt=receipt,raw=raw,
                    lineage=json.loads((proof/"projection_lineage.json").read_bytes()))
