"""Provision only the owner-approved isolated free-tier Ask Data Worker and widget.
Never print API tokens, Turnstile secret, raw Cloudflare errors or request bodies.
No billing/plan mutation. No production route or live model test."""
import hashlib,json,os,re,sys,time,urllib.request,urllib.error,uuid
from pathlib import Path
src,out=map(Path,sys.argv[1:3])
token=os.environ.get("CLOUDFLARE_API_TOKEN","").strip()
account=os.environ.get("CLOUDFLARE_ACCOUNT_ID","").strip()
assert token and re.fullmatch(r"[a-fA-F0-9]{32}",account),"Missing/invalid existing Cloudflare Actions credentials"
base="https://api.cloudflare.com/client/v4/accounts/"+account
name="air-alerts-ask-journal-preview"
widget_name="Air Alerts Ask Data isolated preview 2026-12-15"
origin="https://olegbalakin-cmyk.github.io"
host="olegbalakin-cmyk.github.io"
tag="ask-data-journal-preview-20261215"
class ApiError(Exception):
 def __init__(self,label,status,errors):
  self.status=status
  self.codes=[e.get("code") for e in errors if isinstance(e,dict)]
  self.messages=[str(e.get("message","")) for e in errors if isinstance(e,dict)]
  super().__init__(label+" HTTP "+str(status)+" codes "+str(self.codes))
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

# Both scripts are isolated. No production Worker, widget or data mutations.
import secrets
phase=sys.argv[3]
assert phase in ("proof","live","cleanup")
probe_name="air-alerts-ask-journal-native-proof"
probe_tag="ask-data-journal-native-proof-20261215"
db_name="air-alerts-ask-journal-test"
sub,_=api("GET","/workers/subdomain",label="Existing subdomain")
assert sub.get("subdomain")=="fototransistor"
scripts,_=api("GET","/workers/scripts",label="List workers")
def existing(script,owned):
 records=[x for x in scripts if x.get("id")==script]
 assert len(records)<=1
 if records:assert owned in (records[0].get("tags") or []),"Unowned script: stop"
 return bool(records)
has_probe=existing(probe_name,probe_tag)
has_live=existing(name,tag)
def remove_probe():
 if has_probe:
  api("POST","/workers/scripts/"+probe_name+"/subdomain",payload={"enabled":False,"previews_enabled":False},label="Disable temporary proof route")
  api("DELETE","/workers/scripts/"+probe_name,label="Remove only owned temporary proof Worker")
  print("ASK_NATIVE_PROBE_REMOVED")
if phase=="cleanup":remove_probe();sys.exit(0)
assert not has_live,"Preview Worker already exists; no automatic overwrite"
# Billing read only, do not upgrade.
billing="owner_confirmed_free_subscription_api_unavailable"
try:
 subs,_=api("GET","/subscriptions",label="Subscription read")
 assert not re.search(r"workers[ _-]?(?:paid|unbound|bundled)",json.dumps(subs).lower())
 billing="subscription_read_no_explicit_paid_workers"
except ApiError as e:
 if e.status not in (401,403,404):raise
dbs,info=api("GET","/d1/database?per_page=100",label="D1 inventory")
matches=[d for d in dbs if d.get("name")==db_name];assert len(matches)==1
db=matches[0]["uuid"];assert re.fullmatch(r"[a-f0-9-]{36}",db)
details,_=api("GET","/d1/database/"+db,label="EU test D1")
assert details.get("name")==db_name and details.get("jurisdiction")=="eu"
def sql(s,params=[]):
 x,_=api("POST","/d1/database/"+db+"/query",payload={"sql":s,"params":params},label="Isolated D1 SQL")
 assert len(x)==1 and x[0]["success"] is True
 return x[0]
tables=sql("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' AND name NOT LIKE '_cf_%'")["results"]
assert all(x["name"] in ("ask_journal","ask_journal_maintenance") for x in tables)
assert sql("SELECT COUNT(*) AS n FROM ask_journal")["results"][0]["n"]==0,"Test database is not empty"
if phase=="proof":
 assert not has_probe,"Temporary proof Worker exists: cleanup required"
 for s in re.sub(r"--[^\n]*","",(src/"schema.sql").read_text()).split(";"):
  if s.strip():sql(s.strip())
 out.mkdir(parents=True,exist_ok=True)
 probe_key=secrets.token_hex(32)
 print("::add-mask::"+probe_key)
 # Private runner file, not in artifact output.
 (out.parent/"native-proof-key").write_text(probe_key)
 main="native-proof-worker.mjs"
 worker=probe_name;owner=probe_tag
 bindings=[{"type":"d1","name":"ASK_JOURNAL","database_id":db},{"type":"secret_text","name":"PROOF_TOKEN","text":probe_key}]
 modules=("native-proof-worker.mjs","worker.mjs","journal.mjs","core.mjs","calendar.mjs","interpreter.mjs")
else:
 proof=json.loads((out/"native-proof.json").read_text())
 assert proof["status"]=="PASS" and proof["empty"] is True and proof["scheduledHandler"]=="NATIVE_D1_SIMULATED_EVENT" and proof["realModelCalls"]==0
 assert not has_probe,"Proof Worker still exists"
 widgets,_=api("GET","/challenges/widgets?per_page=20&page=1",label="Existing widgets")
 same=[x for x in widgets if x.get("name")==widget_name]
 assert len(same)==1
 item,_=api("GET","/challenges/widgets/"+same[0]["sitekey"],label="Read existing preview widget")
 assert item.get("domains")==[host] and item.get("mode")=="managed"
 sitekey,secret=item.get("sitekey",""),item.get("secret","")
 assert re.fullmatch(r"0x[A-Za-z0-9_-]{10,60}",sitekey) and len(secret)>20
 print("::add-mask::"+secret)
 main="worker.mjs";worker=name;owner=tag
 bindings=[{"type":"ai","name":"AI"},{"type":"ratelimit","name":"ASK_RATE","namespace_id":"2026121503","simple":{"limit":3,"period":60}},{"type":"ratelimit","name":"ASK_LOG_RATE","namespace_id":"2026121504","simple":{"limit":15,"period":60}},{"type":"plain_text","name":"ALLOWED_ORIGIN","text":origin},{"type":"plain_text","name":"TURNSTILE_HOSTNAME","text":host},{"type":"secret_text","name":"TURNSTILE_SECRET","text":secret},{"type":"d1","name":"ASK_JOURNAL","database_id":db}]
 modules=("worker.mjs","journal.mjs","core.mjs","calendar.mjs","interpreter.mjs")
metadata={"main_module":main,"compatibility_date":"2026-12-14","bindings":bindings,"tags":[owner],"logpush":False,"observability":{"enabled":False}}
boundary="askjournal-"+uuid.uuid4().hex;parts=[]
def add(field,content,ctype,filename=None):
 parts.extend([("--"+boundary+"\r\n").encode(),("Content-Disposition: form-data; name=\""+field+"\""+("; filename=\""+filename+"\"" if filename else "")+"\r\nContent-Type: "+ctype+"\r\n\r\n").encode(),content,b"\r\n"])
add("metadata",json.dumps(metadata).encode(),"application/json")
for f in modules:add(f,(src/f).read_bytes(),"application/javascript+module",f)
parts.append(("--"+boundary+"--\r\n").encode())
uploaded,_=api("PUT","/workers/scripts/"+worker,body=b"".join(parts),content_type="multipart/form-data; boundary="+boundary,label="Upload isolated journal Worker")
assert uploaded.get("id")==worker
route,_=api("POST","/workers/scripts/"+worker+"/subdomain",payload={"enabled":True,"previews_enabled":False},label="Enable only isolated workers.dev")
assert route.get("enabled") is True and route.get("previews_enabled") is False
settings,_=api("GET","/workers/scripts/"+worker+"/settings",label="Read Worker bindings")
actual={x.get("name"):x for x in settings.get("bindings",[])}
expected={x["name"]:x["type"] for x in bindings}
assert set(actual)==set(expected) and all(actual[k].get("type")==v for k,v in expected.items())
assert actual["ASK_JOURNAL"].get("database_id",actual["ASK_JOURNAL"].get("id"))==db
if phase=="proof":
 print("ASK_NATIVE_D1_BINDING_READY")
else:
 cron="17 3 * * *"
 api("PUT","/workers/scripts/"+worker+"/schedules",payload=[{"cron":cron}],label="Daily cleanup schedule")
 schedule,_=api("GET","/workers/scripts/"+worker+"/schedules",label="Verify cleanup schedule")
 assert [x["cron"] for x in schedule["schedules"]]==[cron]
 endpoint="https://"+worker+".fototransistor.workers.dev/interpret"
 config={"mode":"live","endpoint":endpoint,"siteKey":sitekey,"dataUrl":"data.json","origin":origin}
 receipt={"status":"JOURNAL_PREVIEW_CONFIG_PASS","endpoint":endpoint,"databaseName":db_name,"jurisdiction":"eu","nativeD1":True,"schedule":cron,"scheduleTimezone":"UTC","scheduleConfigured":True,"scheduledEventObserved":False,"billing":billing,"modelCalls":0,"noticeRequired":True,"noPublicRead":True,"moduleSHA256":{f:hashlib.sha256((src/f).read_bytes()).hexdigest() for f in modules}}
 (out/"config.json").write_text(json.dumps(config)+"\n")
 (out/"runtime-proof.json").write_text(json.dumps(receipt,indent=2)+"\n")
 print("ASK_JOURNAL_PREVIEW_RUNTIME_PASS","daily 03:17 UTC; first scheduled invocation pending")
