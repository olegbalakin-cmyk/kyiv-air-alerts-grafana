"""Issue #267: isolated, source-level OFF proof; never writes production.
Only read the public municipal JSON and a pinned Git corpus.
The PostgreSQL proof is for a scratch schema in an ephemeral CI service,
NOT the accepted production canonical selector or writer.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

URL = "https://data.kyivcity.gov.ua/dataset/statystyka-povitrianykh-tryvoh-u-misti-kyievi/resource/5e4fb8a8-f0c8-4a12-885f-192d1f0dba75/data/download"
OLD_CUTOFF = "2026-10-26T03:47:49"
HOSTS = {"data.kyivcity.gov.ua", "minio.kyivcity.gov.ua"}
MAX_BYTES = 5_000_000
TZ = ZoneInfo("Europe/Kyiv")
UTC = timezone.utc

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def acquire():
    opener = urllib.request.build_opener(NoRedirect)
    url = URL
    for _ in range(4):
        parsed = urllib.parse.urlsplit(url)
        if parsed.scheme != "https" or parsed.hostname not in HOSTS or parsed.username or parsed.password or parsed.port not in (None, 443):
            raise ValueError("unexpected redirect destination")
        try:
            with opener.open(urllib.request.Request(url, headers={"Accept":"application/json", "User-Agent":"Kyiv-alerts-precision-off-proof/1"}), timeout=20) as r:
                if r.status != 200:
                    raise ValueError("non-200 response")
                raw = r.read(MAX_BYTES+1)
                if len(raw) > MAX_BYTES:
                    raise ValueError("municipal JSON exceeds size cap")
                return raw
        except urllib.error.HTTPError as exc:
            if exc.code not in (301,302,303,307,308):
                raise ValueError("municipal HTTP status " + str(exc.code)) from None
            location = exc.headers.get("Location")
            if not location:
                raise ValueError("redirect without Location") from None
            url = urllib.parse.urljoin(url, location)
        except urllib.error.URLError:
            raise ValueError("municipal network/TLS failure") from None
    raise ValueError("redirect limit exceeded")

def local_text(s):
    return datetime.fromisoformat(s).astimezone(TZ).replace(tzinfo=None).isoformat()

def to_utc(s):
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is not None:
        return dt.astimezone(UTC)
    candidates = {dt.replace(tzinfo=TZ, fold=f).astimezone(UTC) for f in (0,1)}
    candidates = {x for x in candidates if x.astimezone(TZ).replace(tzinfo=None)==dt}
    if len(candidates)!=1:
        raise ValueError("unresolved local DST ambiguity")
    return candidates.pop()

def seconds(s,e):
    return (to_utc(e)-to_utc(s)).total_seconds()

def key(s,e):
    return (s[:16],e[:16])

def compare(raw, baseline):
    source = json.loads(raw)
    if not isinstance(source,list) or len(source)<2736:
        raise ValueError("municipal snapshot missing/incomplete")
    seen=set(); exact=[]
    for r in source:
        if (r["CATUTTC"]!="UA80000000000093317" or r["type"]!="Повітряна тривога"
                or not isinstance(r["uid"],str) or not r["uid"].isdigit() or r["uid"] in seen):
            raise ValueError("unexpected municipal identity/scope")
        seen.add(r["uid"])
        s,e=r["dateTimeStart"],r["dateTimeEnd"]
        if not all(re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?", t) for t in (s,e)):
            raise ValueError("unexpected municipal precision")
        if datetime.fromisoformat(s)>=datetime.fromisoformat(e):
            raise ValueError("nonpositive local interval")
        exact.append((s,e,r["uid"]))
    exact.sort()
    if any(a[1]>b[0] for a,b in zip(exact,exact[1:])):
        raise ValueError("municipal local overlaps")
    base=sorted(baseline,key=lambda r:to_utc(r["start"]))
    if any(to_utc(r["start"])>=to_utc(r["end"]) for r in base):
        raise ValueError("nonpositive baseline")
    if any(to_utc(a["end"])>to_utc(b["start"]) for a,b in zip(base,base[1:])):
        raise ValueError("baseline overlaps")
    prefix=[(local_text(r["start"]),local_text(r["end"])) for r in base if r["source"]=="official_json"]
    if len(prefix)!=2736 or prefix != [(s,e) for s,e,_ in exact if e<=OLD_CUTOFF]:
        raise ValueError("old exact prefix changed; do not replace automatically")
    if any(r["source"] not in {"official_json","kyiv_digital_live"} for r in base):
        raise ValueError("unexpected baseline source")
    fresh=[(s,e,uid) for s,e,uid in exact if e>OLD_CUTOFF]
    last=max(local_text(r["end"]) for r in base)
    cutoff=min(last,exact[-1][1])
    eligible=[r for r in base if r["source"]=="kyiv_digital_live" and local_text(r["end"])[:16]<=cutoff[:16]]
    witnesses=[(s,e,uid) for s,e,uid in fresh if e[:16]<=cutoff[:16]]
    oldkeys=[key(local_text(r["start"]),local_text(r["end"])) for r in eligible]
    newkeys=[key(s,e) for s,e,_ in witnesses]
    if len(set(oldkeys))!=len(oldkeys) or len(set(newkeys))!=len(newkeys) or oldkeys!=newkeys:
        raise ValueError("unmatched/ambiguous/reordered covered events; hold for review")
    bykey={key(s,e):(s,e,uid) for s,e,uid in witnesses}
    pairs=[]; out=[]
    for r in base:
        s,e=local_text(r["start"]),local_text(r["end"])
        k=key(s,e)
        if r["source"]!="kyiv_digital_live" or k not in bykey:
            out.append(r);continue
        ns,ne,uid=bykey[k]
        if (to_utc(r["start"]).second or to_utc(r["end"]).second or to_utc(r["start"]).microsecond or to_utc(r["end"]).microsecond):
            raise ValueError("not a verified minute fallback")
        proposed=dict(r,start=to_utc(ns).isoformat(),end=to_utc(ne).isoformat(),source="official_json")
        pairs.append({"old_start":r["start"],"old_end":r["end"],"new_start":proposed["start"],"new_end":proposed["end"],"municipal_uid":uid,"raw_start":ns,"raw_end":ne})
        out.append(proposed)
    if len(out)!=len(base) or any(to_utc(a["end"])>to_utc(b["start"]) for a,b in zip(out,out[1:])):
        raise ValueError("replacement introduces count/overlap defect")
    if len({(to_utc(r["start"]),to_utc(r["end"])) for r in out})!=len(out):
        raise ValueError("duplicate output")
    delta=[seconds(p["new_start"],p["new_end"])-seconds(p["old_start"],p["old_end"]) for p in pairs]
    return {"publication_allowed":False,"scope":"source-corpus only; production selector NOT run",
        "source_sha256":hashlib.sha256(raw).hexdigest(),"source_bytes":len(raw),"source_count":len(exact),
        "source_cutoff":exact[-1][1],"baseline_count":len(base),"candidate_count":len(out),
        "matched":len(pairs),"held_new_source_beyond_baseline":len(fresh)-len(witnesses),
        "remaining_minute":sum(r["source"]=="kyiv_digital_live" for r in out),
        "before_seconds":sum(seconds(r["start"],r["end"]) for r in base),
        "after_seconds":sum(seconds(r["start"],r["end"]) for r in out),
        "signed_seconds":sum(delta),"absolute_episode_seconds":sum(map(abs,delta)),
        "longer":sum(x>0 for x in delta),"shorter":sum(x<0 for x in delta),"equal":sum(x==0 for x in delta),
        "pairs":pairs}

def pg_proof(report):
    # Hard-coded loopback service, no production connection parameters accepted.
    # Input literals restricted to validated datetime and numeric municipal IDs.
    pairs=report["pairs"]
    if not pairs:
        raise ValueError("no upgrades to exercise")
    literals=[]
    for p in pairs:
        vals=[to_utc(p[k]).isoformat() for k in ("old_start","old_end","new_start","new_end")]
        if not all(re.fullmatch(r"[0-9T:.+\-]+",v) for v in vals) or not p["municipal_uid"].isdigit():
            raise ValueError("invalid scratch SQL input")
        literals.append("("+",".join("'"+v+"'" for v in vals+[p["municipal_uid"]])+")")
    n=len(pairs)
    sql = """
BEGIN;
CREATE TEMP TABLE witness(os timestamptz, oe timestamptz, ns timestamptz, ne timestamptz, sid text PRIMARY KEY);
INSERT INTO witness VALUES """ + ",".join(literals) + """;
CREATE TEMP TABLE evidence(s timestamptz,e timestamptz,precision text,PRIMARY KEY(s,e));
CREATE TEMP TABLE active(sid text PRIMARY KEY,s timestamptz,e timestamptz,precision text, UNIQUE(s,e),CHECK(e>s));
INSERT INTO evidence SELECT os,oe,'minute' FROM witness;
INSERT INTO active SELECT sid,os,oe,'minute' FROM witness;
INSERT INTO evidence SELECT ns,ne,'second' FROM witness ON CONFLICT DO NOTHING;
UPDATE active a SET s=w.ns,e=w.ne,precision='second' FROM witness w WHERE a.sid=w.sid AND a.precision='minute' AND (a.s,a.e)=(w.os,w.oe);
-- Repeat exact correction and simulate fallback: neither may alter selected exact rows.
UPDATE active a SET s=w.ns,e=w.ne,precision='second' FROM witness w WHERE a.sid=w.sid AND a.precision='minute';
UPDATE active a SET s=w.os,e=w.oe,precision='minute' FROM witness w WHERE a.sid=w.sid AND a.precision='minute';
DO $$ BEGIN
IF (SELECT count(*) FROM active) <> """+str(n)+""" OR EXISTS(SELECT 1 FROM active a JOIN witness w USING(sid) WHERE (a.s,a.e,a.precision) IS DISTINCT FROM (w.ns,w.ne,'second'::text)) THEN RAISE EXCEPTION 'readback mismatch'; END IF;
IF EXISTS(SELECT 1 FROM witness w LEFT JOIN evidence e ON (w.os,w.oe)=(e.s,e.e) WHERE e.s IS NULL) THEN RAISE EXCEPTION 'lost old evidence'; END IF;
IF EXISTS(SELECT 1 FROM (SELECT s,lag(e) OVER(ORDER BY s) AS prev FROM active) q WHERE prev>s) THEN RAISE EXCEPTION 'overlap'; END IF;
END $$;
-- Fractional precision proof, independent of municipal source's whole seconds.
CREATE TEMP TABLE fractions(t timestamptz);
INSERT INTO fractions VALUES ('2026-11-01T12:00:00.123456Z');
DO $$ BEGIN IF (SELECT t FROM fractions) <> '2026-11-01T12:00:00.123456Z'::timestamptz THEN RAISE EXCEPTION 'fractional precision lost'; END IF; END $$;
ROLLBACK;
"""
    subprocess.run(["psql","-X","-w","-h","127.0.0.1","-p","5432","-U","postgres","-d","postgres","-v","ON_ERROR_STOP=1","-q"],input=sql,text=True,check=True,timeout=30,env={"PGPASSWORD":"scratch-only"})
    report["scratch_postgres"]="PASS: old evidence retained, exact selection idempotent, no downgrade/overlap, fractional roundtrip, rollback"

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--baseline",required=True,type=Path)
    ap.add_argument("--source",type=Path,help="owner snapshot, no network")
    ap.add_argument("--postgres",action="store_true")
    ap.add_argument("--output",required=True,type=Path)
    args=ap.parse_args()
    raw=args.source.read_bytes() if args.source else acquire()
    report=compare(raw,json.loads(args.baseline.read_bytes()))
    report["acquisition"]="owner_attachment" if args.source else "bounded_https"
    if args.postgres:
        pg_proof(report)
    args.output.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
    print(json.dumps({k:v for k,v in report.items() if k!="pairs"},ensure_ascii=False))

if __name__=="__main__":
    main()
