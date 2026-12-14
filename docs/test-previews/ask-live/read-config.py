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
out.mkdir(parents=True,exist_ok=True)
config={"mode":"live","endpoint":endpoint,"siteKey":sitekey,"dataUrl":"data.json","origin":origin}
(out/"config.json").write_text(json.dumps(config)+"\n")
(out/"configuration-proof.json").write_text(json.dumps({"status":"CONFIGURATION_ONLY","endpoint":endpoint,"bindings":bindings,"route":routing,"widgetMode":"managed","realModelCalls":0},indent=2)+"\n")
req=urllib.request.Request(endpoint,method="OPTIONS",headers={"Origin":origin,"Access-Control-Request-Method":"POST","Access-Control-Request-Headers":"Content-Type"})
try:
 with urllib.request.urlopen(req,timeout=15) as res:status=res.status;headers=res.headers;raw=res.read(512)
except urllib.error.HTTPError as e:status=e.code;headers=e.headers;raw=e.read(512)
except Exception as e:
 print("ASK_DIRECT_ROUTE_NETWORK_ERROR",type(e).__name__);sys.exit(0)
safe_headers={k:v for k,v in headers.items() if k.lower() in ("server","content-type","cf-ray","cf-mitigated","access-control-allow-origin","via")}
print("ASK_DIRECT_ROUTE_RESULT",json.dumps({"status":status,"headers":safe_headers,"body":raw.decode("utf-8","replace")[:200]}))
