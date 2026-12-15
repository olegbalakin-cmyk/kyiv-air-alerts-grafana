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
name="air-alerts-ask-data-prod"
widget_name="Air Alerts Ask Data production"
origin="https://ukraine-air-alerts.netlify.app"
host="ukraine-air-alerts.netlify.app"
tag="ask-data-production-20261215"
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
# Never change a subscription. Owner already confirmed Free; if the billing
# endpoint is readable and explicitly shows Workers Paid, refuse this release.
billing="owner_confirmed_free_subscription_api_unavailable"
try:
 subs,_=api("GET","/subscriptions",label="Subscription read")
 s=json.dumps(subs).lower()
 if re.search(r"workers[ _-]?(?:paid|unbound|bundled)",s):raise RuntimeError("Workers Paid subscription detected; stop")
 billing="subscription_read_no_explicit_paid_workers"
except ApiError as e:
 if e.status not in (401,403,404):raise
print("ASK_FREE_GATE",billing)
scripts,_=api("GET","/workers/scripts",label="List workers")
assert isinstance(scripts,list)
existing=[x for x in scripts if x.get("id")==name]
assert len(existing)<=1
if existing:
 assert tag in (existing[0].get("tags") or []),"Existing Worker is not the isolated preview; no overwrite"
 # Refuse modification if any different consumer/custom domain has been attached.
 detail,_=api("GET","/workers/workers",label="Worker route inventory")
 record=next((x for x in detail if x.get("name")==name),None)
 assert record is not None
 refs=record.get("references") or {}
 assert not any(refs.get(k) for k in ("domains","workers","queues","durable_objects","dispatch_namespace_outbounds")),"Preview worker has external dependencies"
sub,_=api("GET","/workers/subdomain",label="Verify existing workers.dev subdomain")
domain=sub.get("subdomain")
assert domain=="fototransistor","Unexpected account subdomain; do not modify it"
widgets,pagination=api("GET","/challenges/widgets?per_page=20&page=1",label="List Turnstile widgets")
assert isinstance(widgets,list)
assert int(pagination.get("total_count",len(widgets)))<=20,"Free widget limit"
same=[x for x in widgets if x.get("name")==widget_name]
assert len(same)<=1
if same:
 item,_=api("GET","/challenges/widgets/"+same[0]["sitekey"],label="Read existing isolated widget")
else:
 assert len(widgets)<20,"No free Turnstile widget slots"
 item,_=api("POST","/challenges/widgets",payload={"domains":[host],"mode":"managed","name":widget_name,"clearance_level":"no_clearance"},label="Create isolated Turnstile widget")
assert item.get("mode")=="managed" and item.get("domains")==[host],"Turnstile configuration mismatch"
sitekey,secret=item.get("sitekey",""),item.get("secret","")
assert re.fullmatch(r"0x[A-Za-z0-9_-]{10,60}",sitekey) and len(secret)>20 and not secret.startswith(("1x000","2x000","3x000")),"Expected real Turnstile credentials"
print("::add-mask::"+secret)
metadata={"main_module":"worker.mjs","compatibility_date":"2026-12-14","bindings":[{"type":"ai","name":"AI"},{"type":"ratelimit","name":"ASK_RATE","namespace_id":"2026121502","simple":{"limit":3,"period":60}},{"type":"plain_text","name":"ALLOWED_ORIGIN","text":origin},{"type":"plain_text","name":"TURNSTILE_HOSTNAME","text":host},{"type":"secret_text","name":"TURNSTILE_SECRET","text":secret}],"tags":[tag],"logpush":False,"observability":{"enabled":False}}
boundary="askdata-"+uuid.uuid4().hex
parts=[]
def add(field,content,ctype,filename=None):
 parts.extend([("--"+boundary+"\r\n").encode(),("Content-Disposition: form-data; name=\""+field+"\""+("; filename=\""+filename+"\"" if filename else "")+"\r\nContent-Type: "+ctype+"\r\n\r\n").encode(),content,b"\r\n"])
add("metadata",json.dumps(metadata).encode(),"application/json")
for f in ("worker.mjs","core.mjs","interpreter.mjs","calendar.mjs"):add(f,(src/f).read_bytes(),"application/javascript+module",f)
parts.append(("--"+boundary+"--\r\n").encode())
uploaded,_=api("PUT","/workers/scripts/"+name,body=b"".join(parts),content_type="multipart/form-data; boundary="+boundary,label="Upload isolated protected Worker")
assert uploaded.get("id")==name
routing,_=api("POST","/workers/scripts/"+name+"/subdomain",payload={"enabled":True,"previews_enabled":False},label="Enable only preview worker.dev route")
assert routing.get("enabled") is True and routing.get("previews_enabled") is False
endpoint="https://"+name+"."+domain+".workers.dev/interpret"

assert endpoint=="https://air-alerts-ask-data-prod.fototransistor.workers.dev/interpret"
settings,_=api("GET","/workers/scripts/"+name+"/settings",label="Verify new production Worker bindings")
bindings={x.get("name"):x for x in settings.get("bindings",[])}
expected={"AI":"ai","ASK_RATE":"ratelimit","ALLOWED_ORIGIN":"plain_text","TURNSTILE_HOSTNAME":"plain_text","TURNSTILE_SECRET":"secret_text"}
assert set(bindings)==set(expected) and all(bindings[k].get("type")==v for k,v in expected.items())
assert bindings["ALLOWED_ORIGIN"].get("text")==origin and bindings["TURNSTILE_HOSTNAME"].get("text")==host
out.mkdir(parents=True,exist_ok=True)
config={"mode":"live","endpoint":endpoint,"siteKey":sitekey,"dataUrl":"https://raw.githubusercontent.com/olegbalakin-cmyk/kyiv-air-alerts-grafana/site-prod/kyiv-air-alerts-grafana/data/dashboard_data.json","origin":origin}
receipt={"status":"PRODUCTION_CONFIG_ONLY","endpoint":endpoint,"hostname":host,"freeGate":billing,"rateLimit":"3/min/IP approximate","moduleSHA256":{f:hashlib.sha256((src/f).read_bytes()).hexdigest() for f in ("worker.mjs","core.mjs","calendar.mjs","interpreter.mjs")},"route":routing,"modelCalls":0,"billingMutation":False,"previewMutation":False}
(out/"config.json").write_text(json.dumps(config)+"\n")
(out/"runtime-proof.json").write_text(json.dumps(receipt,indent=2)+"\n")
print("ASK_PRODUCTION_RUNTIME_CONFIG_PASS",endpoint)
