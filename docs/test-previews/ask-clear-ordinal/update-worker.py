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
# Exact existing preview resource; no create, billing, route or widget mutation.
scripts,_=api("GET","/workers/scripts",label="Read Worker list")
record=next((x for x in scripts if x.get("id")==name),None)
assert record and tag in (record.get("tags") or [])
route,_=api("GET","/workers/scripts/"+name+"/subdomain",label="Read existing route")
assert route.get("enabled") is True and route.get("previews_enabled") is False
settings,_=api("GET","/workers/scripts/"+name+"/settings",label="Read existing bindings")
bindings={x.get("name"):x for x in settings.get("bindings",[])}
expected={"AI":"ai","ASK_RATE":"ratelimit","ASK_LOG_RATE":"ratelimit","ALLOWED_ORIGIN":"plain_text","TURNSTILE_HOSTNAME":"plain_text","TURNSTILE_SECRET":"secret_text","ASK_JOURNAL":"d1"}
assert set(bindings)==set(expected) and all(bindings[k].get("type")==v for k,v in expected.items())
assert bindings["ALLOWED_ORIGIN"].get("text")==origin and bindings["TURNSTILE_HOSTNAME"].get("text")==host
dbs,_=api("GET","/d1/database?per_page=100",label="Read test D1 inventory")
matches=[d for d in dbs if d.get("name")=="air-alerts-ask-journal-test"];assert len(matches)==1
db=matches[0]["uuid"];assert bindings["ASK_JOURNAL"].get("database_id",bindings["ASK_JOURNAL"].get("id"))==db
schedule,_=api("GET","/workers/scripts/"+name+"/schedules",label="Read existing daily cleanup")
assert [x["cron"] for x in schedule["schedules"]]==["17 3 * * *"]
widgets,_=api("GET","/challenges/widgets?per_page=20&page=1",label="Read existing widgets")
same=[x for x in widgets if x.get("name")==widget_name]
assert len(same)==1 and same[0].get("domains")==[host] and same[0].get("mode")=="managed"
item,_=api("GET","/challenges/widgets/"+same[0]["sitekey"],label="Read existing widget")
sitekey,secret=item.get("sitekey",""),item.get("secret","")
assert re.fullmatch(r"0x[A-Za-z0-9_-]{10,60}",sitekey) and len(secret)>20
print("::add-mask::"+secret)
metadata={"main_module":"worker.mjs","compatibility_date":"2026-12-14","bindings":[{"type":"ai","name":"AI"},{"type":"ratelimit","name":"ASK_RATE","namespace_id":"2026121503","simple":{"limit":3,"period":60}},{"type":"ratelimit","name":"ASK_LOG_RATE","namespace_id":"2026121504","simple":{"limit":15,"period":60}},{"type":"d1","name":"ASK_JOURNAL","database_id":db},{"type":"plain_text","name":"ALLOWED_ORIGIN","text":origin},{"type":"plain_text","name":"TURNSTILE_HOSTNAME","text":host},{"type":"secret_text","name":"TURNSTILE_SECRET","text":secret}],"tags":[tag],"logpush":False,"observability":{"enabled":False}}
boundary="askdata-"+uuid.uuid4().hex
parts=[]
def add(field,content,ctype,filename=None):
 parts.extend([("--"+boundary+"\r\n").encode(),("Content-Disposition: form-data; name=\""+field+"\""+("; filename=\""+filename+"\"" if filename else "")+"\r\nContent-Type: "+ctype+"\r\n\r\n").encode(),content,b"\r\n"])
add("metadata",json.dumps(metadata).encode(),"application/json")
for f in ("worker.mjs","core.mjs","interpreter.mjs","calendar.mjs","journal.mjs"):add(f,(src/f).read_bytes(),"application/javascript+module",f)
parts.append(("--"+boundary+"--\r\n").encode())
uploaded,_=api("PUT","/workers/scripts/"+name,body=b"".join(parts),content_type="multipart/form-data; boundary="+boundary,label="Upload isolated protected Worker")
assert uploaded.get("id")==name
routing,_=api("GET","/workers/scripts/"+name+"/subdomain",label="Verify unchanged route")
assert routing==route
after,_=api("GET","/workers/scripts/"+name+"/settings",label="Verify retained bindings")
actual={x.get("name"):x for x in after.get("bindings",[])}
assert set(actual)==set(expected) and all(actual[k].get("type")==v for k,v in expected.items())
assert actual["ASK_JOURNAL"].get("database_id",actual["ASK_JOURNAL"].get("id"))==db
assert actual["ALLOWED_ORIGIN"].get("text")==origin and actual["TURNSTILE_HOSTNAME"].get("text")==host
cron,_=api("GET","/workers/scripts/"+name+"/schedules",label="Verify unchanged purge cron")
assert [x["cron"] for x in cron["schedules"]]==["17 3 * * *"]
out.mkdir(parents=True,exist_ok=True)
(out/"worker-update.json").write_text(json.dumps({"status":"PREVIEW_WORKER_UPDATED","script":name,"moduleSHA256":{f:hashlib.sha256((src/f).read_bytes()).hexdigest() for f in ("worker.mjs","core.mjs","calendar.mjs","interpreter.mjs")},"routeUnchanged":True,"newResources":0},indent=2))
print("ASK_CLEAR_ORDINAL_WORKER_UPDATE_PASS")
