"""Execute the unmodified aggregation functions from the pinned test-only producer; no network or data writes."""
import ast,sys,math,json,tempfile
from collections import defaultdict
from datetime import date,datetime,time,timedelta,timezone
from zoneinfo import ZoneInfo
from pathlib import Path
from dataclasses import dataclass

@dataclass
class Alert:
    start:datetime
    end:datetime
    source:str

TZ=ZoneInfo("Europe/Kyiv"); UTC=timezone.utc; SLOT_MINUTES=15; SLOT_SECONDS=900
source=Path(sys.argv[1])
parsed=ast.parse(source.read_text())
# Definitions only: skip module imports, main, and any top-level I/O.
mod=ast.Module(body=[node for node in parsed.body if isinstance(node,ast.FunctionDef) or (isinstance(node,ast.ImportFrom) and node.module=="__future__")],type_ignores=[])
exec(compile(mod,str(source),"exec"),globals())
def dt(d,h,m=0,s=0):return datetime(2026,1,d,h,m,s,tzinfo=TZ)
def event(a,b):return Alert(a,b,"synthetic")
def row(alerts):return build_exploration_city(alerts,date(2026,1,1),date(2026,1,3),label="synthetic",source_type="exact_city")["monthly"][0]
a=[event(dt(1,10),dt(1,10,0,10)),event(dt(2,11),dt(2,11,5)),event(dt(3,23,59),datetime(2026,1,4,0,1,tzinfo=TZ))]
r=row(a)
assert r["shortest_alert_seconds"]==10
assert r["completed_positive_alerts"]==3
assert r["longest_alert_min"]==5
assert r["alerts_started"]==3
assert row([])["shortest_alert_seconds"] is None
assert row([])["completed_positive_alerts"]==0
r=row(a+[event(dt(2,13),dt(2,13))])
assert r["shortest_alert_seconds"]==10 and r["completed_positive_alerts"]==3 and r["alerts_started"]==4
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/"synthetic.json"
 p.write_text(json.dumps([{"start":dt(1,10).isoformat(),"end":dt(1,10,0,10).isoformat()},{"start":dt(2,11).isoformat(),"end":None},{"start":dt(2,13).isoformat(),"end":dt(2,13).isoformat()},{"start":dt(3,14).isoformat(),"end":dt(3,13).isoformat()}]))
 loaded=load_kyiv(p)
 assert len(loaded)==1 and row(loaded)["shortest_alert_seconds"]==10
print("PRODUCER_SYNTHETIC_PASS: full cross-midnight duration, min, max parity, empty, zero, open, reversed")
