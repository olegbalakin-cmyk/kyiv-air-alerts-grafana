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
name="air-alerts-ask-data-preview"
widget_name="Air Alerts Ask Data isolated preview 2026-12-15"
origin="https://olegbalakin-cmyk.github.io"
host="olegbalakin-cmyk.github.io"
tag="ask-data-isolated-preview-20261215"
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
billing="owner_confirmed_free_subscription_api_unavailable"
sub,_=api("GET","/workers/subdomain",label="Read workers.dev subdomain")
domain=sub.get("subdomain");assert re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}",domain or "")
scripts,_=api("GET","/workers/scripts",label="Read Worker list")
record=next((x for x in scripts if x.get("id")==name),None)
assert record and tag in (record.get("tags") or []),"Expected isolated Worker ownership tag not found"
routing,_=api("GET","/workers/scripts/"+name+"/subdomain",label="Read route")
settings,_=api("GET","/workers/scripts/"+name+"/settings",label="Read Worker settings")
bindings={x.get("name"):x.get("type") for x in settings.get("bindings",[])}
expected={"AI":"ai","ASK_RATE":"ratelimit","ALLOWED_ORIGIN":"plain_text","TURNSTILE_HOSTNAME":"plain_text","TURNSTILE_SECRET":"secret_text"}
assert all(bindings.get(k)==v for k,v in expected.items()),("Binding types mismatch",bindings)
assert routing.get("enabled") is True
widgets,_=api("GET","/challenges/widgets?per_page=20&page=1",label="Read widgets")
same=[x for x in widgets if x.get("name")==widget_name]
assert len(same)==1 and same[0].get("domains")==[host] and same[0].get("mode")=="managed"
sitekey=same[0]["sitekey"]
created_subdomain=False
endpoint="https://"+name+"."+domain+".workers.dev/interpret"
print("ASK_ROUTE_CONFIG",json.dumps({"endpoint":endpoint,"route":routing,"bindingTypes":bindings,"widgetMode":same[0].get("mode")}))
def probe(method,headers,body=None):
 req=urllib.request.Request(endpoint,data=body,method=method,headers=headers)
 try:
  with urllib.request.urlopen(req,timeout=15) as res:return res.status,dict(res.headers),res.read(10000)
 except urllib.error.HTTPError as e:return e.code,dict(e.headers),e.read(10000)
for attempt in range(10):
 try:
  status,h,_=probe("OPTIONS",{"Origin":origin,"Access-Control-Request-Method":"POST","Access-Control-Request-Headers":"Content-Type"})
  print('ASK_ROUTE_PROBE',attempt+1,status,'content-type',next((v for k,v in h.items() if k.lower()=='content-type'),'unknown'))
  if status==204:break
 except (TimeoutError,urllib.error.URLError) as e:print('ASK_ROUTE_PROBE',attempt+1,type(e).__name__)
 time.sleep(4)
else:raise RuntimeError("Worker route not ready")
assert any(k.lower()=="access-control-allow-origin" and v==origin for k,v in h.items())
status,_,body=probe("POST",{"Origin":"https://unrelated.example","Content-Type":"application/json"},b'{}')
assert status==403 and json.loads(body)["error"]=="origin"
status,_,body=probe("POST",{"Origin":origin,"Content-Type":"application/json"},b'{}')
assert status==400 and json.loads(body)["error"]=="invalid_question"
# A deliberately invalid token must fail BEFORE inference; no synthetic bypass.
status,_,body=probe("POST",{"Origin":origin,"Content-Type":"application/json"},json.dumps({"question":"Historical count for Kyiv in October 2026","token":"invalid-token-for-negative-test"}).encode())
assert status==403 and json.loads(body)["error"]=="challenge","Real server challenge rejection not proven"
out.mkdir(parents=True,exist_ok=True)
config={"mode":"live","endpoint":endpoint,"siteKey":sitekey,"dataUrl":"data.json","origin":origin}
receipt={"status":"PROTECTED_ENDPOINT_PASS","worker":name,"endpoint":endpoint,"sitekey":sitekey,"origin":origin,"hostname":host,"freeGate":billing,"createdAccountSubdomain":created_subdomain,"rateLimit":"3/min/IP approximate per location","model":"@cf/google/gemma-4-26b-a4b-it","workerSha256":hashlib.sha256((src/"worker.mjs").read_bytes()).hexdigest(),"realModelCalls":0,"checks":{"cors":204,"wrongOrigin":403,"missingToken":400,"invalidToken":403},"productionRoutes":False}
(out/"config.json").write_text(json.dumps(config)+"\n")
(out/"runtime-proof.json").write_text(json.dumps(receipt,indent=2)+"\n")
print("ASK_PROTECTED_ENDPOINT_PASS",endpoint,"real calls 0")
