"""Shared C2 writer / C6 read-only verifier for anchored Sevinfo92 repairs.

Primary raw response receipt remains intact. Reserve proof is additive and never
substitutes source coverage or claims primary authorship. Whole-channel outages
cannot be promoted without independent continuity; this implementation blocks.
"""
from __future__ import annotations
import base64
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
try:
    from . import sevastopol_reserve as reserve
except ImportError:
    import sevastopol_reserve as reserve

SCHEMA="sevinfo92-anchored-boundary-v1"
LIMIT=2_000_000


def require(ok,code):
    if not ok: raise ValueError(code)


def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()


def interval(p):
    return reserve.at(p.get("start",p.get("start_at"))),reserve.at(p.get("end",p.get("end_at")))


def anomaly_key(a):
    if a["type"]=="missing_end_before_new_start":
        return ("missing_end",int(a["start_id"]),int(a["next_start_id"]))
    if a["type"]=="orphan_end":
        return ("missing_start",int(a["end_id"]))
    return None


def proposal_key(p):
    if p["kind"]=="missing_end":
        return ("missing_end",int(p["primary_start_id"]),int(p["primary_next_start_id"]))
    if p["kind"]=="missing_start":
        return ("missing_start",int(p["primary_end_id"]))
    raise ValueError("RESERVE_UNKNOWN_PROPOSAL")


def pair_from_proof(proof):
    p=proof["proposal"]
    s,e=interval(p)
    require(s<e,"RESERVE_BAD_INTERVAL")
    if p["kind"]=="missing_end":
        sid=int(p["primary_start_id"])
        eid=None
        su=f"https://t.me/razvozhaev/{sid}"
        eu=p["reserve_evidence"][1]["url"]
    elif p["kind"]=="missing_start":
        eid=int(p["primary_end_id"])
        sid=-eid
        su=p["reserve_evidence"][1]["url"]
        eu=f"https://t.me/razvozhaev/{eid}"
    else:
        raise ValueError("RESERVE_UNKNOWN_PROPOSAL")
    return {"start":s.isoformat(),"end":e.isoformat(),"start_id":sid,"end_id":eid,
            "duration_min":round((e-s).total_seconds()/60,3),"start_url":su,"end_url":eu,
            "correction":{"kind":"sevinfo92_anchored_boundary","source":"sevinfo92",
                          "reserve_proof_sha256":digest(proof),"reserve_proof":proof}}


def primary_messages(primary,pages):
    from bs4 import BeautifulSoup
    messages={}
    old=None
    for page in pages:
        raw=base64.b64decode(page["body_base64"],validate=True)
        require(hashlib.sha256(raw).hexdigest()==page["body_sha256"],"RESERVE_PRIMARY_BODY_SHA")
        soup=BeautifulSoup(raw,"html.parser")
        for e in soup.select(".tgme_widget_message"):
            require(str(e.get("data-post","")).startswith("razvozhaev/"),"RESERVE_PRIMARY_CHANNEL")
        expected=primary.SOURCE_URL if old is None else primary.SOURCE_URL+"?before="+str(old)
        require(page["url"]==expected,"RESERVE_PRIMARY_PAGINATION")
        rows=primary.parse_page(raw.decode("utf-8"))
        require(bool(rows) and len({m["id"] for m in rows})==len(rows),"RESERVE_PRIMARY_ROWS")
        require(old is None or max(m["id"] for m in rows)<old,"RESERVE_PRIMARY_PAGINATION")
        old=min(m["id"] for m in rows)
        messages.update({m["id"]:m for m in rows})
    return sorted(messages.values(),key=lambda m:(m["at"],m["id"]))


def replay_proof(proof, anomaly, primary_pairs, corpus, read_at):
    require(proof.get("schema")==SCHEMA and len(json.dumps(proof))<=LIMIT,"RESERVE_PROOF_SIZE_OR_SCHEMA")
    require(proposal_key(proof["proposal"])==anomaly_key(anomaly),"RESERVE_ANOMALY_BINDING")
    require(all(reserve.at(p["started_at"])>=reserve.at(proof["checked"]) for p in proof["pages"]),
            "RESERVE_CAPTURE_BEFORE_PRIMARY_FAILURE")
    candidate=interval(proof["proposal"])
    # Anchors for missing-start must actually occur in raw primary history.
    others=[p for p in corpus if interval(p)!=candidate]
    combined=list(primary_pairs)+others
    def saved(cutoff):
        return proof["pages"]
    result=reserve.recover(primary_state="verified",anomalies=[anomaly],pairs=combined,
                          previous=proof["previous"],checked=proof["checked"],
                          collector=saved,clock=lambda:reserve.at(read_at))
    require(result["status"]=="ANCHORED_CANDIDATE_REVIEW_REQUIRED" and
            result["proposals"]==[proof["proposal"]],"RESERVE_REPLAY_MISMATCH")
    return candidate


def verify_extension(primary,row,corpus,*,read_at,stored=None):
    """Verify every repair against current primary raw pages and reserve bytes.
    Returns anomaly identifiers eligible for suppression in Active23.
    """
    ext=row.get("sevastopol_reserve")
    if ext is None:
        require("sevastopol_reserve_sha256" not in row,"RESERVE_EXTENSION_MISSING")
        return set()
    require(row.get("city_key")=="sevastopol" and row.get("source_key")=="sevastopol_history",
            "RESERVE_WRONG_CITY")
    require(row.get("sevastopol_reserve_sha256")==digest(ext) and
            ext.get("schema")==SCHEMA and isinstance(ext.get("proofs"),list) and ext["proofs"],
            "RESERVE_EXTENSION_SHA")
    require(len(ext["proofs"])<=10,"RESERVE_TOO_MANY_PROOFS")
    require(primary.source_capture_reaches_checkpoint(row["pages"],row["previous_checkpoint"]),
            "RESERVE_PRIMARY_CONTINUITY")
    pairs,anomalies=primary.pair_recent(primary_messages(primary,row["pages"]))
    bykey={anomaly_key(a):a for a in anomalies if anomaly_key(a) is not None}
    require(len(bykey)==sum(anomaly_key(a) is not None for a in anomalies),"RESERVE_DUPLICATE_ANOMALY")
    seen=set()
    prior,checked=reserve.at(row["previous_checked_at"]),reserve.at(row["last_checked_at"])
    for proof in ext["proofs"]:
        key=proposal_key(proof["proposal"])
        require(key in bykey and key not in seen,"RESERVE_MISSING_OR_DUPLICATE_ANOMALY")
        # New evidence is from this run; historical evidence is only reusable if
        # exact anchor and raw proof remain stable and it precedes the previous poll.
        original_previous,original_checked=reserve.at(proof["previous"]),reserve.at(proof["checked"])
        require((original_previous==prior and original_checked==checked) or
                original_previous<original_checked<=prior,"RESERVE_INCIDENT_CLOCK")
        event=replay_proof(proof,bykey[key],pairs,corpus,read_at)
        require(sum(interval(p)==event for p in corpus)==1,"RESERVE_CORPUS_MEMBERSHIP")
        if stored is not None:
            require(sum(p==pair_from_proof(proof) for p in stored)==1,"RESERVE_STORE_MEMBERSHIP")
        seen.add(key)
    return seen


def apply_recovery(primary,current,anomalies,*,original_store,pages,previous,collector=reserve.collect,clock=None):
    """Apply at most one new uniquely anchored repair, retaining previous proofs.
    Called only from the regular collector's post-manual-correction hook.
    """
    checked=reserve.at(pages[0]["captured_at"])
    now=clock or (lambda:datetime.now(timezone.utc))
    require(primary.source_capture_reaches_checkpoint(pages,previous),"RESERVE_PRIMARY_CONTINUITY")
    old_reserve=any(p.get("correction",{}).get("kind")=="sevinfo92_anchored_boundary" for p in original_store)
    if not old_reserve:
        new=any((a["type"]=="orphan_end" and reserve.at(a["end"]["at"])>reserve.at(previous["last_checked_at"])) or
                (a["type"]=="missing_end_before_new_start" and reserve.at(a["next_start"]["at"])>reserve.at(previous["last_checked_at"]))
                for a in anomalies)
        if not new:
            return anomalies,[],"PRIMARY_OK_NO_RESERVE_REQUEST"
    raw_pairs,raw_anomalies=primary.pair_recent(primary_messages(primary,pages))
    raw_keys={anomaly_key(a):a for a in raw_anomalies if anomaly_key(a)}
    resolved=set()
    proofs=[]
    # Prefer returned primary only if the physical interval agrees exactly.
    # Otherwise block publication rather than mutate the canonical history.
    for old in original_store:
        corr=old.get("correction",{})
        if corr.get("kind")!="sevinfo92_anchored_boundary": continue
        proof=corr["reserve_proof"]
        require(old==pair_from_proof(proof),"RESERVE_STORED_PROOF_DRIFT")
        key=proposal_key(proof["proposal"])
        matching=[p for p in raw_pairs if
                  (key[0]=="missing_end" and p["start_id"]==key[1]) or
                  (key[0]=="missing_start" and p["end_id"]==key[1])]
        if matching:
            require(len(matching)==1 and interval(matching[0])==interval(old),"RESERVE_PRIMARY_RETURN_CONFLICT")
            if old["start_id"]!=matching[0]["start_id"]:
                current.pop(old["start_id"],None)
            continue
        if key not in raw_keys: continue
        require(current.get(old["start_id"])==old,"RESERVE_STORED_PAIR_CHANGED")
        replay_proof(proof,raw_keys[key],raw_pairs,list(current.values()),now())
        resolved.add(key);proofs.append(proof)
    unresolved=[a for a in anomalies if anomaly_key(a) not in resolved]
    # The reserve reader treats old gaps and authentic open starts as no request.
    result=reserve.recover(primary_state="verified",anomalies=unresolved,pairs=list(current.values()),
                           previous=previous["last_checked_at"],checked=checked,
                           collector=collector,clock=now)
    if result["status"]=="ANCHORED_CANDIDATE_REVIEW_REQUIRED":
        proposal=result["proposals"][0]
        key=proposal_key(proposal)
        require(key in raw_keys,"RESERVE_PRIMARY_ANCHOR_MISSING")
        proof={"schema":SCHEMA,"proposal":proposal,"pages":result["pages"],
               "previous":reserve.at(previous["last_checked_at"]).isoformat(),"checked":checked.isoformat()}
        replay_proof(proof,raw_keys[key],raw_pairs,list(current.values()),now())
        pair=pair_from_proof(proof)
        require(pair["start_id"] not in current,"RESERVE_PRIMARY_ID_COLLISION")
        current[pair["start_id"]]=pair
        proofs.append(proof);resolved.add(key)
        unresolved=[a for a in unresolved if anomaly_key(a)!=key]
    elif result["status"]!="PRIMARY_OK_NO_RESERVE_REQUEST":
        raise ValueError("RESERVE_NOT_UNAMBIGUOUS:"+result["status"])
    return unresolved,proofs,result["status"]
