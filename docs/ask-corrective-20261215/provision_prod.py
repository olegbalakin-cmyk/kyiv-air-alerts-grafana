"""Provision only a separate approved free-tier production journal runtime.

Old production Worker and existing widget are not changed. Nothing is published
to the dashboard here; the new endpoint is switched only by the verified release.
"""
import hashlib,json,os,re,sys,time,urllib.request,urllib.error,uuid
from pathlib import Path
src,out,cfg_path=map(Path,sys.argv[1:4])
cfg=json.loads(cfg_path.read_text())
token=os.environ.get("CLOUDFLARE_API_TOKEN","").strip()
account=os.environ.get("CLOUDFLARE_ACCOUNT_ID","").strip()
assert token and re.fullmatch(r"[a-fA-F0-9]{32}",account)
base="https://api.cloudflare.com/client/v4/accounts/"+account
name="air-alerts-ask-journal-prod"
db_name="air-alerts-ask-journal-prod"
tag="ask-journal-prod-20261215"
host="ukraine-air-alerts.netlify.app";origin="https://"+host
cron="17 3 * * *"
assert cfg["origin"]==origin and cfg["endpoint"]=="https://"+name+".fototransistor.workers.dev/interpret"
assert cfg["mode"]=="live" and cfg["dataUrl"]=="https://raw.githubusercontent.com/olegbalakin-cmyk/kyiv-air-alerts-grafana/site-prod/kyiv-air-alerts-grafana/data/dashboard_data.json"
class ApiError(Exception):
 def __init__(self,label,status,errors):
  self.status=status
  super().__init__(label+" HTTP "+str(status)+" codes "+str([e.get("code") for e in errors if isinstance(e,dict)]))
def api(method,path,payload=None,body=None,content_type="application/json",label="Cloudflare API"):
 if payload is not None:body=json.dumps(payload).encode()
 req=urllib.request.Request(base+path,data=body,method=method,headers={"Authorization":"Bearer "+token,"Content-Type":content_type,"Accept":"application/json"})
 try:
  with urllib.request.urlopen(req,timeout=60) as res:status=res.status;raw=res.read(4000000)
 except urllib.error.HTTPError as e:status=e.code;raw=e.read(200000)
 try:d=json.loads(raw)
 except Exception:raise ApiError(label,status,[]) from None
 if status>=300 or d.get("success") is not True:raise ApiError(label,status,d.get("errors",[]))
 return d["result"],d.get("result_info",{})
sub,_=api("GET","/workers/subdomain");assert sub["subdomain"]=="fototransistor"
billing="owner_confirmed_free_subscription_api_unavailable"
try:
 subs,_=api("GET","/subscriptions",label="Subscription read")
 assert not re.search(r"workers[ _-]?(?:paid|unbound|bundled)",json.dumps(subs).lower())
 billing="subscription_read_no_explicit_paid_workers"
except ApiError as e:
 if e.status not in (401,403,404):raise
dbs,info=api("GET","/d1/database?per_page=100",label="Database inventory")
assert info.get("total_count",len(dbs))<=len(dbs)
def finddb(n):
 rows=[x for x in dbs if x["name"]==n]
 assert len(rows)<=1
 return rows[0] if rows else None
test=finddb("air-alerts-ask-journal-test");assert test
def sql(db,q,params=None):
 a,_=api("POST","/d1/database/"+db+"/query",payload={"sql":q,"params":params or []},label="Bound D1 SQL")
 assert len(a)==1 and a[0]["success"] is True
 return a[0]["results"]
# The prior positive real browser request is independently required. Only counts
# are returned; neither its content nor receipt nor identity is exported.
positive=sql(test["uuid"],"SELECT COUNT(*) AS n FROM ask_attempts a JOIN ask_journal j ON j.receipt_hash=a.receipt_hash WHERE a.stage='planned' AND j.report_status='answered' AND j.operation='last_clear_day'")[0]["n"]
assert positive>=1,"NO_REAL_PROTECTED_RETEST"
print("PRODUCTION_GATE_REAL_PREVIEW_ANSWERED",positive)
old,_=api("GET","/workers/scripts/air-alerts-ask-data-prod/settings",label="Read existing production Worker")
old_types={b["name"]:b["type"] for b in old["bindings"]}
assert old_types=={"AI":"ai","ALLOWED_ORIGIN":"plain_text","ASK_RATE":"ratelimit","TURNSTILE_HOSTNAME":"plain_text","TURNSTILE_SECRET":"secret_text"}
widget,_=api("GET","/challenges/widgets/"+cfg["siteKey"],label="Read existing production widget")
assert widget["sitekey"]==cfg["siteKey"] and widget["domains"]==[host] and widget["mode"]=="managed"
secret=widget["secret"];assert len(secret)>20;print("::add-mask::"+secret)
scripts,_=api("GET","/workers/scripts",label="Read Worker inventory")
existing=[x for x in scripts if x["id"]==name];assert len(existing)<=1
if existing:assert tag in existing[0].get("tags",[]),"Unexpected existing production-journal Worker"
record=finddb(db_name);created=False
if not record:
 record,_=api("POST","/d1/database",payload={"name":db_name,"jurisdiction":"eu","read_replication":{"mode":"disabled"}},label="Create separate production D1");created=True
db=record["uuid"];assert re.fullmatch(r"[a-f0-9-]{36}",db) and db!=test["uuid"]
details,_=api("GET","/d1/database/"+db,label="Verify production EU D1")
assert details["name"]==db_name and details["jurisdiction"]=="eu"
tables=sql(db,"SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' AND name NOT LIKE '_cf_%'")
assert {x["name"] for x in tables}<={"ask_journal","ask_journal_maintenance","ask_attempts"}
for st in re.sub(r"--[^\n]*","",(src/"schema.sql").read_text()).split(";"):
 if st.strip():sql(db,st.strip())
# Production data collection is not enabled on the existing frontend; require an
# empty new database. Exercise native inserts/updates/joins on synthetic rows only.
assert sql(db,"SELECT COUNT(*) AS n FROM ask_journal")[0]["n"]==0
assert sql(db,"SELECT COUNT(*) AS n FROM ask_attempts")[0]["n"]==0
probe=uuid.uuid4().hex;receipt=hashlib.sha256(probe.encode()).hexdigest();now=int(time.time()*1000)
try:
 sql(db,"INSERT INTO ask_attempts(request_id,created_at,question,redacted,stage) VALUES(?,?,?,?,?)",[probe,now,"synthetic production proof",0,"accepted"])
 assert sql(db,"SELECT stage FROM ask_attempts WHERE request_id=?",[probe])==[{"stage":"accepted"}]
 sql(db,"INSERT INTO ask_journal(receipt_hash,created_at,question,redacted,model,app_version,operation,interpretation_status,report_status,answer,feedback) VALUES(?,?,?,?,?,?,?,?,?,?,?)",[receipt,now,"synthetic production proof",0,"synthetic","production-proof","last_clear_day","planned","answered","synthetic answer",-1])
 sql(db,"UPDATE ask_attempts SET stage=?,finished_at=?,receipt_hash=? WHERE request_id=?",["planned",now,receipt,probe])
 assert sql(db,"SELECT a.stage,j.report_status,j.feedback FROM ask_attempts a JOIN ask_journal j ON j.receipt_hash=a.receipt_hash WHERE a.request_id=?",[probe])==[{"stage":"planned","report_status":"answered","feedback":-1}]
finally:
 sql(db,"DELETE FROM ask_attempts WHERE request_id=?",[probe]);sql(db,"DELETE FROM ask_journal WHERE receipt_hash=?",[receipt])
assert sql(db,"SELECT COUNT(*) AS n FROM ask_journal")[0]["n"]==0 and sql(db,"SELECT COUNT(*) AS n FROM ask_attempts")[0]["n"]==0
bindings=[{"type":"ai","name":"AI"},{"type":"ratelimit","name":"ASK_RATE","namespace_id":"2026121505","simple":{"limit":3,"period":60}},{"type":"ratelimit","name":"ASK_LOG_RATE","namespace_id":"2026121506","simple":{"limit":15,"period":60}},{"type":"plain_text","name":"ALLOWED_ORIGIN","text":origin},{"type":"plain_text","name":"TURNSTILE_HOSTNAME","text":host},{"type":"secret_text","name":"TURNSTILE_SECRET","text":secret},{"type":"d1","name":"ASK_JOURNAL","database_id":db}]
metadata={"main_module":"worker.mjs","compatibility_date":"2026-12-14","bindings":bindings,"tags":[tag],"logpush":False,"observability":{"enabled":False}}
modules=("worker.mjs","core.mjs","interpreter.mjs","calendar.mjs","journal.mjs","attempts.mjs")
boundary="askprod-"+uuid.uuid4().hex;parts=[]
def add(field,content,ctype,filename=None):
 parts.extend([("--"+boundary+"\r\n").encode(),("Content-Disposition: form-data; name=\""+field+"\""+("; filename=\""+filename+"\"" if filename else "")+"\r\nContent-Type: "+ctype+"\r\n\r\n").encode(),content,b"\r\n"])
add("metadata",json.dumps(metadata).encode(),"application/json")
for f in modules:add(f,(src/f).read_bytes(),"application/javascript+module",f)
parts.append(("--"+boundary+"--\r\n").encode())
uploaded,_=api("PUT","/workers/scripts/"+name,body=b"".join(parts),content_type="multipart/form-data; boundary="+boundary,label="Upload separate protected production Worker")
assert uploaded["id"]==name
route,_=api("POST","/workers/scripts/"+name+"/subdomain",payload={"enabled":True,"previews_enabled":False},label="Enable only new protected route")
assert route.get("enabled") is True and route.get("previews_enabled") is False
settings,_=api("GET","/workers/scripts/"+name+"/settings",label="Verify bindings")
actual={x["name"]:x for x in settings["bindings"]}
expected={x["name"]:x["type"] for x in bindings}
assert {k:v["type"] for k,v in actual.items()}==expected
assert actual["ASK_JOURNAL"].get("database_id",actual["ASK_JOURNAL"].get("id"))==db
assert actual["ALLOWED_ORIGIN"]["text"]==origin and actual["TURNSTILE_HOSTNAME"]["text"]==host
api("PUT","/workers/scripts/"+name+"/schedules",payload=[{"cron":cron}],label="Configure daily 90-day purge")
sched,_=api("GET","/workers/scripts/"+name+"/schedules");assert [s["cron"] for s in sched["schedules"]]==[cron]
after,_=api("GET","/workers/scripts/air-alerts-ask-data-prod/settings")
assert {b["name"]:b["type"] for b in after["bindings"]}==old_types
out.mkdir(parents=True,exist_ok=True)
(out/"config.json").write_text(json.dumps(cfg)+"\n")
(out/"runtime-proof.json").write_text(json.dumps({"status":"PROTECTED_PRODUCTION_JOURNAL_READY","database":db_name,"jurisdiction":"eu","databaseCreated":created,"nativeSyntheticPass":True,"empty":True,"worker":name,"moduleSHA256":{f:hashlib.sha256((src/f).read_bytes()).hexdigest() for f in modules},"cron":cron,"physicalCronObserved":False,"billing":billing,"oldWorkerUnchanged":True,"realPreviewAnswered":positive,"realModelCalls":0,"netlifyChanged":False},indent=2))
print("PROTECTED_PRODUCTION_JOURNAL_READY","EU; separate worker and D1; existing worker/widget unchanged; daily purge configured")
