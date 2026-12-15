"""Restore the exact verified corrective archive, publish once, relock, verify.

No data or source changes. The previous Worker is left intact for rollback.
"""
import concurrent.futures,hashlib,io,json,os,re,subprocess,sys,tarfile,urllib.request,zipfile
from pathlib import Path
src,archive,monthly,out=map(lambda x:Path(x).resolve(),sys.argv[1:5]);out.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(monthly/"ops"));import seo_monthly_publish as mp
sys.path.insert(0,str(src/"kyiv-air-alerts-grafana/scripts"));import one_shot_locked_netlify_deploy as pub
EXPECTED="2e376fea1bb8c14c9332885f0497eff4779f231c"
PREVIOUS="6b21033a428d5f71e0b06fb2"
SITE="https://ukraine-air-alerts.netlify.app"
token=os.environ.get("NETLIFY_AUTH_TOKEN","").strip();assert token
def sha(x):return hashlib.sha256(x).hexdigest()
def git(*args):return subprocess.check_output(["git","-C",str(src),*args],text=True).strip()
def gate():
 assert git("rev-parse","HEAD")==EXPECTED
 assert git("ls-remote","origin","refs/heads/site-prod").split()[0]==EXPECTED,"SITE_PROD_ADVANCED"
 assert pub.verify_published_locked(token,PREVIOUS),"NETLIFY_BASELINE_CHANGED_OR_UNLOCKED"
gate()
root=src/"_site";assert not root.exists();root.mkdir()
with zipfile.ZipFile(archive) as z:
 def read(suffix):
  m=[x for x in z.namelist() if x==suffix or x.endswith("/"+suffix)]
  assert len(m)==1,suffix
  return z.read(m[0])
 assert read("candidate-commit.txt").decode().strip()==EXPECTED
 assert read("candidate-tree.txt").decode().strip()==git("rev-parse","HEAD^{tree}")
 a=json.loads(read("archive.json"));assert a["status"]=="PASS" and a["cities"]==23 and a["candidateMonths"]==415 and a["novemberPages"]==46
 tour=json.loads(read("tour/report.json"));assert tour["status"]=="PASS" and len(tour["cases"])==6 and all(c["steps"]==10 for c in tour["cases"])
 k=json.loads(read("existing-browser/report.json"));assert k["verdict"]=="PASS" and len(k["cases"])==138
 runtime=json.loads(read("runtime/runtime-proof.json"));assert runtime["status"]=="PROTECTED_PRODUCTION_JOURNAL_READY" and runtime["oldWorkerUnchanged"] is True and runtime["realPreviewAnswered"]>=1 and runtime["nativeSyntheticPass"] is True and runtime["empty"] is True
 neg=json.loads(read("runtime/browser-negative.json"));assert neg["status"]=="PASS" and neg["realModelCalls"]==0
 raw=read("verified-site.tar.gz");assert sha(raw)==read("verified-site.sha256").decode().strip()
 with tarfile.open(fileobj=io.BytesIO(raw),mode="r:gz") as t:
  seen=set()
  for member in t.getmembers():
   dst=(root/member.name).resolve()
   assert dst.is_relative_to(root.resolve()) and dst not in seen;seen.add(dst)
   if member.isdir():dst.mkdir(parents=True,exist_ok=True);continue
   assert member.isfile() and not member.issym() and not member.islnk()
   dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(t.extractfile(member).read())
 inventory={}
 for line in read("verified-site-files.sha256").decode().splitlines():
  m=re.fullmatch(r"([a-f0-9]{64})  \./(.+)",line);assert m,line[:80]
  p=(root/m[2]).resolve();assert p.is_relative_to(root.resolve()) and p not in inventory
  inventory[p]=m[1]
 assert set(inventory)=={p.resolve() for p in root.rglob("*") if p.is_file()}
 assert all(sha(p.read_bytes())==d for p,d in inventory.items())
 assert json.loads((root/"ask-inline-config.json").read_text())==json.loads(read("runtime/config.json"))
assert (root/"data.json").read_bytes()==(src/"kyiv-air-alerts-grafana/data/dashboard_data.json").read_bytes()
for f in mp.PUBLISH_ASSETS:
 assert (root/f).read_bytes()==(src/"kyiv-air-alerts-grafana/pages-preview"/f).read_bytes(),f
manifest=json.loads((root/"static-archive-manifest.json").read_text());index=(root/"historical-daily-kpi.json").read_bytes()
assert manifest["verified_full_months"]==415 and manifest["cities"]==23 and manifest["source_sha256"]==sha(index)
assert manifest["source_sha256"]==a["sourceSHA256"]
subprocess.run(["python3",str(src/"kyiv-air-alerts-grafana/scripts/verify_ask_data_release.py"),str(root),"--production"],check=True)
assert "--no-build" in (src/"kyiv-air-alerts-grafana/scripts/one_shot_locked_netlify_deploy.py").read_text()
print("EXACT_CORRECTIVE_BUNDLE_READY",len(inventory),"files",sha(raw))
# Final fail-closed check before invoking the existing guarded publisher.
gate()
request=pub.request
def bound_request(tok,path,method="GET"):
 if method=="POST" and path.endswith("/unlock"):
  assert path=="/deploys/"+PREVIOUS+"/unlock"
  assert pub.verify_published_locked(tok,PREVIOUS)
 return request(tok,path,method)
pub.request=bound_request
cwd=Path.cwd()
try:
 os.chdir(src);deployed=pub.release(subprocess.run,token,out/"netlify-production-deploy.json")
finally:os.chdir(cwd)
assert pub.verify_published_locked(token,deployed)
(out/"lock-proof.json").write_text(json.dumps({"id":deployed,"previous":PREVIOUS,"ready":True,"published":True,"locked":True,"source":EXPECTED},indent=2))
print("CORRECTIVE_PUBLISHED_LOCKED",deployed)
# Exact payload witnesses, except HTML where only known Netlify RUM may differ.
def fetch(host,path):
 req=urllib.request.Request(host+"/"+path,headers={"Cache-Control":"no-cache","User-Agent":"AirAlertsCorrectivePostcheck/1.0"})
 with urllib.request.urlopen(req,timeout=40) as f:
  assert f.status==200
  return f.read(64*1024*1024)
immutable="https://"+deployed+"--ukraine-air-alerts.netlify.app"
assets=mp.PUBLISH_ASSETS+mp.GENERATED_ASSETS
def verify_asset(task):
 host,asset=task
 assert fetch(host,asset)==(root/asset).read_bytes(),("ASSET_DRIFT",host,asset)
 return asset
routes=["","en/","stats/open-data/","en/stats/open-data/"]
for city in sorted(manifest["per_city_months"]):
 for locale in ("","en/"):routes.append(locale+"stats/"+city+"/2026-11/")
def verify_page(route):
 actual=fetch(SITE,route);expected=(root/route/"index.html").read_bytes()
 assert mp.semantic(actual)==mp.semantic(expected),("HTML_DRIFT",route)
 return route
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
 witnesses=list(pool.map(verify_asset,[(host,f) for host in (SITE,immutable) for f in assets]))
 pages=list(pool.map(verify_page,routes))
assert len(pages)==50 and pub.verify_published_locked(token,deployed)
(out/"postcheck.json").write_text(json.dumps({"status":"PASS","id":deployed,"assetsBothHosts":len(witnesses),"pages":len(pages),"archiveMonths":415,"sitemapUrls":manifest["sitemap_url_count"],"locked":True,"source":EXPECTED},indent=2))
print("CORRECTIVE_PRODUCTION_POSTCHECK_PASS",len(witnesses),"asset witnesses",len(pages),"pages")
