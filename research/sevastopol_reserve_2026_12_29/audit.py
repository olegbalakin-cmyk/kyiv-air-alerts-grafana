#!/usr/bin/env python3
"""Read-only, bounded Sevastopol secondary-source retrospective audit."""
from __future__ import annotations
import argparse, collections, hashlib, json, re, statistics, time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse
import requests
from bs4 import BeautifulSoup

UTC = timezone.utc
SOURCES = {
    "lpr1_Crimea_Alarm": ["Севастополь", "Севастополе"],
    "migalka_monitoring": ["Севастополь", "Севастополе"],
    "sevinfo92": ["воздушная тревога", "воздушной тревоги"],
    "stv92ru": ["воздушная тревога", "воздушной тревоги"],
}
USER_AGENT = "kyiv-air-alerts-grafana/1.0 (bounded historical source audit)"
MAX_PER_QUERY = 180
MATCH_SECONDS = 300

def at(v):
    x = datetime.fromisoformat(v.replace("Z", "+00:00"))
    if x.tzinfo is None:
        raise ValueError("naive timestamp")
    return x.astimezone(UTC)

def normalized(s):
    return " ".join(s.lower().replace("ё","е").split())

def kind(text, channel):
    # Explicit city-level air alarm only, not a generic UAV or regional threat.
    s = normalized(text).split("----------", 1)[0]
    if channel in ("lpr1_Crimea_Alarm", "migalka_monitoring") and not re.search(r"\bсевастопол[ьяею]\b", s):
        return None
    if re.search(r"(?:отбой|отменен[ао]?|снята|отмена)\s+(?:режима\s+)?воздушн(?:ой|ая|ую)\s+тревог",s):
        return "end"
    if re.search(r"воздушн(?:ая|ой|ую)\s+тревог[аиу]\s+(?:отменена|снята|завершена|отбой)", s):
        return "end"
    if re.search(r"\bвоздушная\s+тревога\b", s) and not re.search(r"\b(отбой|отмен[ае]|снята|завершена|действует|сохраняется|продолжается|длилась|была)\b",s):
        return "start"
    if re.search(r"(?:объявил[аи]?|объявлен[ао]?|объявляется)\s+(?:в\s+севастополе\s+)?воздушную\s+тревогу",s):
        return "start"
    return None

def parse_tg(raw, channel):
    soup = BeautifulSoup(raw, "html.parser")
    result = []
    for wrap in soup.select(".tgme_widget_message_wrap"):
        msg, tm = wrap.select_one(".tgme_widget_message"), wrap.select_one("time[datetime]")
        if not msg or not tm:
            continue
        post = (msg.get("data-post") or "").split("/")
        if len(post)!=2 or post[0].lower()!=channel.lower() or not post[1].isdigit():
            continue
        txt=wrap.select_one(".tgme_widget_message_text")
        result.append(dict(id=int(post[1]), at=at(tm["datetime"]), text=" ".join(txt.stripped_strings) if txt else "",
                           url="https://t.me/"+channel+"/"+post[1]))
    return result

def fetch_query(session, channel, query, cutoff, out):
    found, pages = {}, []
    before = None
    status = "PAGE_CAP"
    for _ in range(MAX_PER_QUERY):
        params = {"q":query} if query else {}
        if before is not None: params["before"]=before
        try:
            r=session.get("https://t.me/s/"+channel, params=params, timeout=20)
            r.raise_for_status()
            if urlparse(r.url).hostname!="t.me": raise ValueError("redirect host")
            raw=r.content
            rows=parse_tg(raw,channel)
            page={"url":r.url,"sha256":hashlib.sha256(raw).hexdigest(),"rows":len(rows)}
            pages.append(page)
            if not rows:
                status="EMPTY_OR_SEARCH_EXHAUSTED"
                break
            oldest=min(x["id"] for x in rows)
            page.update(oldest_at=min(x["at"] for x in rows).isoformat(),
                        newest_at=max(x["at"] for x in rows).isoformat(), oldest_id=oldest)
            if before is not None and (oldest>=before or max(x["id"] for x in rows)>=before):
                status="PAGINATION_STALLED"
                break
            for row in rows:
                found[row["id"]]=row
            if min(x["at"] for x in rows)<=cutoff:
                status="REACHED_CUTOFF"
                break
            before=oldest
            time.sleep(.2)
        except Exception as exc:
            status="FETCH_ERROR:"+type(exc).__name__
            if isinstance(exc,requests.HTTPError): status+=":"+str(exc.response.status_code)
            break
    return list(found.values()),dict(query=query,status=status,pages=pages,rows=len(found))

def match_one(ref, cand):
    # Chronological maximum-cardinality/minimum-total-error matching.
    n,m=len(ref),len(cand)
    dp=[[ (0,0,()) for _ in range(m+1)] for _ in range(n+1)]
    for i in range(1,n+1):
        for j in range(1,m+1):
            options=[dp[i-1][j],dp[i][j-1]]
            delta=abs((ref[i-1][1]-cand[j-1]["at"]).total_seconds())
            if delta<=MATCH_SECONDS:
                a,b,c=dp[i-1][j-1]; options.append((a+1,b-delta,c+((i-1,j-1),)))
            dp[i][j]=max(options,key=lambda x:(x[0],x[1]))
    return [(ref[i][0],cand[j],(cand[j]["at"]-ref[i][1]).total_seconds()) for i,j in dp[n][m][2]]

def metrics(pairs, candidates):
    matches={}
    result={}
    for k in ("start","end"):
        ref=sorted([(i,at(x[k])) for i,x in enumerate(pairs)],key=lambda x:x[1])
        can=sorted([x for x in candidates if x["kind"]==k],key=lambda x:x["at"])
        mm=match_one(ref,can);matches[k]={i for i,_,_ in mm}
        errs=[abs(e) for _,_,e in mm]
        result[k]={"reference":len(ref),"candidates":len(can),"matched":len(mm),
                   "within_60s":sum(e<=60 for e in errs),
                   "median_abs_seconds":statistics.median(errs) if errs else None,
                   "unmatched_candidates":len(can)-len(mm)}
    result["both_endpoints_matched"]=len(matches["start"]&matches["end"])
    result["reference_pairs"]=len(pairs)
    result["holdout_corrections"]=[{"start_id":p["start_id"],"start_matched":i in matches["start"],"end_matched":i in matches["end"]}
                                   for i,p in enumerate(pairs) if p.get("correction")]
    return result

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--baseline",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cutoff",default="2026-10-29T00:00:00+02:00")
    args=p.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    baseline=args.baseline.read_bytes();data=json.loads(baseline)
    start=at(args.cutoff);end=at(data["meta"]["updated_at"])
    pairs=[p for p in data["pairs"] if start<=at(p["start"]) and at(p["end"])<=end]
    report={"baseline_sha256":hashlib.sha256(baseline).hexdigest(),"cutoff_utc":start.isoformat(),
            "baseline_observed_at":end.isoformat(),"reference_pairs":len(pairs),
            "match_seconds":MATCH_SECONDS,"sources":{}}
    session=requests.Session();session.headers.update({"User-Agent":USER_AGENT,"Accept-Language":"ru,uk;q=0.8"})
    for channel,queries in SOURCES.items():
        byid={};runs=[]
        for q in [""]:
            # Search-mode result ended prematurely; try the chronological public feed.
            rows,diag=fetch_query(session,channel,q,start-timedelta(days=1),args.out)
            byid.update({x["id"]:x for x in rows});runs.append(diag)
        selected=[]
        for row in byid.values():
            k=kind(row["text"],channel)
            if k and start<=row["at"]<=end:
                selected.append(dict(row,kind=k))
        report["sources"][channel]={"query_runs":runs,"complete_window":all(x["status"]=="REACHED_CUTOFF" for x in runs),
                                    "metrics":metrics(pairs,selected)}
        (args.out/(channel+".json")).write_text(json.dumps([{**x,"at":x["at"].isoformat()} for x in sorted(selected,key=lambda x:x["at"])],ensure_ascii=False,indent=2))
        print(channel,[(d["status"],len(d["pages"]),d["rows"],d["pages"][-1] if d["pages"] else None) for d in runs],report["sources"][channel]["metrics"],flush=True)
    report["sources"]["stv92ru_MAX"]={"complete_window":False,"status":"UNTESTED_MAX_ARCHIVE_FILTER; Telegram STV is distinct and never substitutes for MAX"}
    (args.out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
