"""Change code only on the existing preview journal Worker. Preserve all bindings."""
import email.parser,email.policy,hashlib,json,os,re,sys,time,urllib.request,urllib.error,uuid
from pathlib import Path
src,prior,out=map(Path,sys.argv[1:4])
mode=sys.argv[4] if len(sys.argv)>4 else "promote"
assert mode in ("promote","restore")
token=os.environ["CLOUDFLARE_API_TOKEN"].strip();account=os.environ["CLOUDFLARE_ACCOUNT_ID"].strip()
assert token and re.fullmatch(r"[a-fA-F0-9]{32}",account)
base="https://api.cloudflare.com/client/v4/accounts/"+account
name="air-alerts-ask-journal-preview";path="/workers/scripts/"+name
origin="https://olegbalakin-cmyk.github.io"
modules=("worker.mjs","core.mjs","interpreter.mjs","calendar.mjs","journal.mjs","attempts.mjs")
def request(method,url,body=None,ctype=None):
 h={"Authorization":"Bearer "+token}
 if ctype:h["Content-Type"]=ctype
 q=urllib.request.Request(base+url,data=body,headers=h,method=method)
 try:
  with urllib.request.urlopen(q,timeout=60) as f:return f.headers,f.read(5000000)
 except urllib.error.HTTPError as e:raise RuntimeError("CF "+method+" "+url+" HTTP "+str(e.code)) from None
def api(method,url,body=None,ctype=None):
 _,raw=request(method,url,body,ctype)
 j=json.loads(raw);assert j["success"] is True,(method,url);return j["result"]
def hashes(d):return {f:hashlib.sha256(d[f]).hexdigest() for f in modules}
def local(p):return {f:(p/f).read_bytes() for f in modules}
old,new=local(prior),local(src)
assert {f for f in modules if old[f]!=new[f]}=={"core.mjs","interpreter.mjs","calendar.mjs"}
def download():
 h,raw=request("GET",path)
 msg=email.parser.BytesParser(policy=email.policy.default).parsebytes(("Content-Type: "+h["Content-Type"]+"\r\nMIME-Version: 1.0\r\n\r\n").encode()+raw)
 assert msg.is_multipart(),"Expected multipart Worker modules"
 d={}
 for p in msg.iter_parts():
  f=p.get_filename() or p.get_param("name",header="Content-Disposition")
  if f in modules:
   assert f not in d
   d[f]=p.get_payload(decode=True)
 assert set(d)==set(modules),"Worker module set mismatch"
 return d
def snapshot():
 s=api("GET",path+"/settings")
 b={v["name"]:v for v in s["bindings"]}
 assert {k:v["type"] for k,v in b.items()}=={"AI":"ai","ASK_RATE":"ratelimit","ASK_LOG_RATE":"ratelimit","ALLOWED_ORIGIN":"plain_text","TURNSTILE_HOSTNAME":"plain_text","TURNSTILE_SECRET":"secret_text","ASK_JOURNAL":"d1"}
 assert b["ALLOWED_ORIGIN"]["text"]==origin and b["TURNSTILE_HOSTNAME"]["text"]=="olegbalakin-cmyk.github.io"
 dbs=api("GET","/d1/database?per_page=100")
 prod=[d for d in dbs if d["name"]=="air-alerts-ask-journal-prod"];test=[d for d in dbs if d["name"]=="air-alerts-ask-journal-test"]
 assert len(prod)==len(test)==1 and prod[0]["uuid"]!=test[0]["uuid"]
 assert b["ASK_JOURNAL"].get("database_id",b["ASK_JOURNAL"].get("id"))==test[0]["uuid"]
 route=api("GET",path+"/subdomain");assert route["enabled"] is True and route["previews_enabled"] is False
 cron=api("GET",path+"/schedules");assert [x["cron"] for x in cron["schedules"]]==["17 3 * * *"]
 return {"bindings":b,"route":route,"cron":[x["cron"] for x in cron["schedules"]],"compatibility":s.get("compatibility_date"),"flags":s.get("compatibility_flags"),"observability":s.get("observability"),"tags":s.get("tags")}
def upload(d):
 boundary="ask-multi-"+uuid.uuid4().hex;parts=[]
 def part(field,raw,ctype,filename=None):
  parts.extend([("--"+boundary+"\r\n").encode(),("Content-Disposition: form-data; name=\""+field+"\""+("; filename=\""+filename+"\"" if filename else "")+"\r\nContent-Type: "+ctype+"\r\n\r\n").encode(),raw,b"\r\n"])
 part("metadata",json.dumps({"main_module":"worker.mjs"}).encode(),"application/json")
 for f in modules:part(f,d[f],"application/javascript+module",f)
 parts.append(("--"+boundary+"--\r\n").encode())
 result=api("PUT",path+"/content",b"".join(parts),"multipart/form-data; boundary="+boundary)
 assert result.get("id",name)==name
before=snapshot();current=download()
want,expected=(new,old) if mode=="promote" else (old,new)
if hashes(current)==hashes(want):
 assert mode=="restore","Already promoted: refuse duplicate release"
 print("WORKER_ALREADY_RESTORED");sys.exit(0)
assert hashes(current)==hashes(expected),"Unrecognized current Worker content"
try:
 upload(want)
 assert hashes(download())==hashes(want),"Worker content readback mismatch"
 assert snapshot()==before,"Worker settings changed"
except Exception:
 if mode=="promote":
  upload(old)
  assert hashes(download())==hashes(old) and snapshot()==before
  print("WORKER_SAFE_RESTORE_PASS")
 raise
out.mkdir(parents=True,exist_ok=True)
(out/("worker-"+mode+".json")).write_text(json.dumps({"status":"PASS","mode":mode,"worker":name,"moduleSHA256":hashes(want),"previousModuleSHA256":hashes(expected),"bindingsUnchanged":True,"routeUnchanged":True,"cronUnchanged":True,"journalUnchanged":True,"realModelCalls":0},indent=2))
print("RECORDS_PREVIEW_WORKER_"+mode.upper()+"_PASS")

