"""Bounded Sevinfo92 contingency reader. No database or publication authority.

The caller supplies the same-run authenticated primary state and the previous
checkpoint. Only a source failure or a new explicit broken boundary may call
the reserve. This module returns auditable *candidates*, never mutates stores.
"""
from __future__ import annotations

import base64
import hashlib
import re
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from urllib.request import Request, urlopen

CHANNEL = "sevinfo92"
URL = "https://t.me/s/" + CHANNEL
PRIMARY = "razvozhaev"
MAX_PAGES = 60
MAX_BYTES = 2_000_000
TOLERANCE = timedelta(seconds=120)
UTC = timezone.utc
VOID = frozenset("area base br col embed hr img input link meta param source track wbr".split())


def at(value):
    dt = value if isinstance(value, datetime) else datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("NAIVE_TIME")
    return dt.astimezone(UTC)


def kind(text):
    # Only the two exact announcement templates observed in the retrospective.
    text = re.sub(r"[⚡️✅\s]+", " ", text).strip().lower().replace("ё","е")
    text = re.sub(r"\s+следим за ситуацией\s+👉\s+https://max\.ru/sevinfo92$", "", text)
    if re.fullmatch(r"внимание всем! воздушная тревога\s*!", text):
        return "start"
    if re.fullmatch(r"отбой воздушной тревоги[!.]?", text):
        return "end"
    return None


class TelegramPage(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.msg = None
        self.text_depth = None
        self.msg_depth = None
        self.rows = []

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        cls = set(d.get("class","").split())
        if tag not in VOID:
            self.stack.append(tag)
        depth = len(self.stack)
        if "tgme_widget_message" in cls:
            if self.msg is not None:
                raise ValueError("NESTED_MESSAGE")
            post = d.get("data-post","").split("/")
            if len(post) != 2 or post[0].lower() != CHANNEL or not post[1].isdigit():
                raise ValueError("WRONG_CHANNEL")
            self.msg = {"id":int(post[1]),"at":None,"text":[]}
            self.msg_depth = depth
        if self.msg is not None:
            if "tgme_widget_message_text" in cls:
                self.text_depth = depth
            if tag == "time" and "datetime" in d:
                if self.msg["at"] is not None:
                    raise ValueError("MULTIPLE_TIMES")
                self.msg["at"] = at(d["datetime"])
            if tag == "br" and self.text_depth is not None:
                self.msg["text"].append(" ")

    def handle_data(self, data):
        if self.msg is not None and self.text_depth is not None:
            self.msg["text"].append(data)

    def handle_endtag(self, tag):
        if tag not in self.stack:
            return
        index = len(self.stack) - 1 - self.stack[::-1].index(tag)
        if self.text_depth is not None and index < self.text_depth:
            self.text_depth = None
        if self.msg is not None and index < self.msg_depth:
            if self.msg["at"] is None:
                raise ValueError("MISSING_TIME")
            self.msg["text"] = " ".join(self.msg["text"])
            self.rows.append(self.msg)
            self.msg = None
            self.msg_depth = None
        del self.stack[index:]


def parse(raw):
    obj = TelegramPage()
    obj.feed(raw.decode("utf-8"))
    obj.close()
    if obj.msg is not None:
        raise ValueError("TRUNCATED_MESSAGE")
    if len({r["id"] for r in obj.rows}) != len(obj.rows):
        raise ValueError("DUPLICATE_MESSAGE_ID")
    return obj.rows


def fetch_page(url):
    req = Request(url, headers={"User-Agent":"kyiv-air-alerts-grafana/1.0 (contingency history)",
                                "Accept-Language":"ru,uk;q=0.8"})
    started = datetime.now(UTC)
    with urlopen(req, timeout=25) as response:
        if response.status != 200 or response.geturl() != url:
            raise ValueError("SOURCE_IDENTITY_OR_HTTP")
        raw = response.read(MAX_BYTES + 1)
    if not raw or len(raw)>MAX_BYTES:
        raise ValueError("BODY_SIZE")
    return {"url":url,"started_at":started.isoformat(),"captured_at":datetime.now(UTC).isoformat(),
            "body_sha256":hashlib.sha256(raw).hexdigest(),
            "body_base64":base64.b64encode(raw).decode("ascii")}


def replay_pages(pages, *, cutoff, now):
    """Independently verify and replay the retained raw bytes, never cached pairs."""
    if not pages or len(pages)>MAX_PAGES:
        raise ValueError("PAGE_COUNT")
    before = None
    all_rows = []
    for page in pages:
        expected = URL if before is None else URL + "?before=" + str(before)
        if page["url"] != expected:
            raise ValueError("PAGINATION_IDENTITY")
        raw = base64.b64decode(page["body_base64"], validate=True)
        if len(raw)>MAX_BYTES or hashlib.sha256(raw).hexdigest()!=page["body_sha256"]:
            raise ValueError("BODY_HASH")
        if not at(page["started_at"]) <= at(page["captured_at"]) <= at(now):
            raise ValueError("CAPTURE_CLOCK")
        rows = parse(raw)
        if not rows or (before is not None and max(r["id"] for r in rows)>=before):
            raise ValueError("EMPTY_OR_NONMONOTONIC")
        if any(r["at"]>at(page["captured_at"]) for r in rows):
            raise ValueError("FUTURE_MESSAGE")
        before = min(r["id"] for r in rows)
        for row in rows:
            row["page_sha256"] = page["body_sha256"]
            row["kind"] = kind(row["text"])
        all_rows.extend(rows)
    if min(r["at"] for r in all_rows)>at(cutoff):
        raise ValueError("INCOMPLETE_LOOKBACK")
    rows = sorted(all_rows,key=lambda x:x["id"])
    if any(a["at"]>b["at"] for a,b in zip(rows,rows[1:])):
        raise ValueError("NONMONOTONIC_CLOCK")
    return [r for r in rows if r["kind"]]


def collect(cutoff, *, getter=fetch_page):
    pages=[]
    before=None
    for _ in range(MAX_PAGES):
        url=URL if before is None else URL+"?before="+str(before)
        page=getter(url)
        pages.append(page)
        raw=base64.b64decode(page["body_base64"],validate=True)
        rows=parse(raw)
        if not rows or (before is not None and max(r["id"] for r in rows)>=before):
            raise ValueError("PAGINATION_STALLED")
        if min(r["at"] for r in rows)<=at(cutoff):
            return pages
        before=min(r["id"] for r in rows)
    raise ValueError("LOOKBACK_PAGE_LIMIT")


def primary_endpoint(m, expected):
    if not isinstance(m,dict) or int(m["id"])<=0 or m["url"]!=f"https://t.me/{PRIMARY}/{m['id']}":
        raise ValueError("PRIMARY_ENDPOINT_IDENTITY")
    text = re.sub(r"[⚡️✅‼️❗\s]+"," ",m["text"].lower()).strip()
    if expected=="start" and not re.fullmatch(r"(?:внимание всем! )?воздушная тревога\s*!",text):
        raise ValueError("PRIMARY_START_NOT_EXPLICIT")
    if expected=="end" and not re.fullmatch(r"отбой воздушной тревоги[!.]?",text):
        raise ValueError("PRIMARY_END_NOT_EXPLICIT")
    return at(m["at"])


def evidence(row):
    return {"source":CHANNEL,"kind":row["kind"],"id":row["id"],"at":row["at"].isoformat(),
            "url":f"https://t.me/{CHANNEL}/{row['id']}","page_sha256":row["page_sha256"]}


def overlaps(start,end,pairs):
    return any(max(start,at(p["start"]))<min(end,at(p["end"])) for p in pairs)


def unique_match(signals, typ, timestamp):
    matches=[i for i,r in enumerate(signals) if r["kind"]==typ and abs(r["at"]-timestamp)<=TOLERANCE]
    if len(matches)!=1:
        raise ValueError("NO_UNIQUE_ANCHOR")
    return matches[0]


def propose_missing_end(anomaly,signals,pairs,previous,checked):
    """Two primary anchors and exactly one intervening reserve all-clear."""
    start=primary_endpoint(anomaly["start"],"start")
    next_start=primary_endpoint(anomaly["next_start"],"start")
    if not (start<next_start<=checked and previous<next_start and
            int(anomaly["start_id"])==int(anomaly["start"]["id"])<
            int(anomaly["next_start_id"])==int(anomaly["next_start"]["id"])):
        raise ValueError("BOUNDARY_NOT_NEW_OR_ORDERED")
    left=unique_match(signals,"start",start)
    right=unique_match(signals,"start",next_start)
    if right-left!=2 or signals[left+1]["kind"]!="end":
        raise ValueError("AMBIGUOUS_RESERVE_SEQUENCE")
    end=signals[left+1]["at"]
    if not start<end<next_start or overlaps(start,end,pairs):
        raise ValueError("OVERLAP_OR_BAD_INTERVAL")
    return {"kind":"missing_end","start":start.isoformat(),"end":end.isoformat(),
            "primary_start_id":int(anomaly["start_id"]),"primary_next_start_id":int(anomaly["next_start_id"]),
            "reserve_evidence":[evidence(r) for r in signals[left:right+1]]}


def propose_missing_start(anomaly,signals,pairs,previous,checked):
    """A primary completed predecessor and the orphan end anchor a reserve start."""
    end=primary_endpoint(anomaly["end"],"end")
    if not previous<end<=checked or int(anomaly["end_id"])!=int(anomaly["end"]["id"]):
        raise ValueError("BOUNDARY_NOT_NEW_OR_ORDERED")
    prevs=[p for p in pairs if at(p["end"])<end and str(p.get("end_url","")).startswith(f"https://t.me/{PRIMARY}/")]
    if not prevs:
        raise ValueError("NO_PRIMARY_PREDECESSOR")
    predecessor=max(prevs,key=lambda p:at(p["end"]))
    anchor=at(predecessor["end"])
    left=unique_match(signals,"end",anchor)
    right=unique_match(signals,"end",end)
    if right-left!=2 or signals[left+1]["kind"]!="start":
        raise ValueError("AMBIGUOUS_RESERVE_SEQUENCE")
    start=signals[left+1]["at"]
    if not anchor<start<end or overlaps(start,end,pairs):
        raise ValueError("OVERLAP_OR_BAD_INTERVAL")
    return {"kind":"missing_start","start":start.isoformat(),"end":end.isoformat(),
            "primary_end_id":int(anomaly["end_id"]),"primary_predecessor_end_url":predecessor["end_url"],
            "reserve_evidence":[evidence(r) for r in signals[left:right+1]]}


def recover(*, primary_state, anomalies, pairs, previous, checked, collector=collect, clock=None):
    """Run only for a proven primary failure; no modification or promotion.

    primary_state: 'verified' (authenticated primary receipt), 'fetch_failed'
    (HTTP/network failure), 'continuity_failed' (integrity/coverage failure).
    A genuine final open start or old resolved anomaly does not trigger a fetch.
    An outage without a trustworthy primary anchor remains review-only.
    """
    previous,checked=at(previous),at(checked)
    if previous>=checked or primary_state not in ("verified","fetch_failed","continuity_failed"):
        raise ValueError("PRIMARY_STATE_INVALID")
    result={"schema":"sevastopol-reserve-candidate-v1","reserve_source":URL,
            "publication_allowed":False,"primary_state":primary_state,"pages":[],"proposals":[]}
    new=[]
    for a in anomalies:
        if a["type"]=="open_start":
            continue
        if a["type"]=="orphan_end":
            if at(a["end"]["at"])>previous:
                new.append(a)
        elif a["type"]=="missing_end_before_new_start":
            if at(a["next_start"]["at"])>previous:
                new.append(a)
        else:
            raise ValueError("UNKNOWN_PRIMARY_ANOMALY")
    if primary_state=="verified" and not new:
        return {**result,"status":"PRIMARY_OK_NO_RESERVE_REQUEST"}
    # A connection outage has no verifiable primary anchors; fetch bounded
    # diagnostic evidence but never replace the source receipt or its clock.
    times=[previous]
    for a in new:
        if a["type"]=="missing_end_before_new_start":
            times.append(at(a["start"]["at"]))
        else:
            predecessors=[at(p["end"]) for p in pairs if at(p["end"])<at(a["end"]["at"])]
            if predecessors: times.append(max(predecessors))
    cutoff=min(times)-TOLERANCE
    try:
        pages=collector(cutoff)
        result["pages"]=pages
        signals=replay_pages(pages,cutoff=cutoff,now=(clock or (lambda:datetime.now(UTC)))())
        if primary_state!="verified":
            return {**result,"status":"PRIMARY_OUTAGE_REVIEW_REQUIRED"}
        if len(new)!=1:
            return {**result,"status":"AMBIGUOUS_PRIMARY_ANOMALIES"}
        a=new[0]
        proposal=(propose_missing_start if a["type"]=="orphan_end" else propose_missing_end)(
            a,signals,pairs,previous,checked)
        return {**result,"status":"ANCHORED_CANDIDATE_REVIEW_REQUIRED","proposals":[proposal]}
    except (ValueError,OSError,KeyError,TypeError) as exc:
        # Keep failed evidence when available, never claim a successful receipt.
        return {**result,"status":"RESERVE_BLOCKED","error_type":type(exc).__name__}
