"""Publish one verified exact bundle; the prior deploy is always a rollback option."""
import concurrent.futures,hashlib,json,os,subprocess,sys,urllib.request
from pathlib import Path
src,ops,out=map(lambda x:Path(x).resolve(),sys.argv[1:4])
sys.path.insert(0,str(ops/"ops"));import seo_monthly_publish as mp
sys.path.insert(0,str(src/"kyiv-air-alerts-grafana/scripts"));import one_shot_locked_netlify_deploy as pub
expected=os.environ["SOURCE"]
previous="6b228df0d752650278727dc5";base="https://ukraine-air-alerts.netlify.app"
token=os.environ["NETLIFY_AUTH_TOKEN"].strip();assert token
root=src/"_site"
def git(*a):return subprocess.check_output(["git","-C",str(src),*a],text=True).strip()
def sha(b):return hashlib.sha256(b).hexdigest()
def inv():return {str(p.relative_to(root)):sha(p.read_bytes()) for p in root.rglob("*") if p.is_file()}
assert git("rev-parse","HEAD")==expected
assert git("ls-remote","origin","refs/heads/site-prod").split()[0]==expected
assert pub.verify_published_locked(token,previous)
assert inv()==json.loads((out/"files.json").read_text())
assert json.loads((out/"bundle.json").read_text())["status"]=="PASS"
runtime=json.loads((out/"worker-promote.json").read_text());assert runtime["status"]=="PASS" and runtime["bindingsUnchanged"] is True and runtime["cronUnchanged"] is True
assert json.loads((out/"negative.json").read_text())["status"]=="PASS"
assert "ACTUAL_23_CITY_RECORDS_PASS" in (out/"actual-tests.txt").read_text()
assert "ACTUAL_BROWSER_CASES_PASS 24" in (out/"browser.txt").read_text()
assert json.loads((out/"forecast/report.json").read_text())["verdict"]=="PASS"
request=pub.request
def bound(tok,path,method="GET"):
 if method=="POST" and path.endswith("/unlock"):
  assert path=="/deploys/"+previous+"/unlock" and pub.verify_published_locked(tok,previous)
 return request(tok,path,method)
pub.request=bound
cwd=Path.cwd()
try:
 os.chdir(src);deployed=pub.release(subprocess.run,token,out/"netlify-production-deploy.json")
finally:os.chdir(cwd)
assert pub.verify_published_locked(token,deployed)
(out/"lock-proof.json").write_text(json.dumps({"id":deployed,"previous":previous,"ready":True,"published":True,"locked":True,"source":expected},indent=2))
print("MULTILINGUAL_PRODUCTION_PUBLISHED_LOCKED",deployed)
def fetch(host,path):
 req=urllib.request.Request(host+"/"+path,headers={"Cache-Control":"no-cache","User-Agent":"AirAlertsMultilingualPostcheck/1.0"})
 with urllib.request.urlopen(req,timeout=40) as f:
  assert f.status==200
  return f.read(64*1024*1024)
immutable="https://"+deployed+"--ukraine-air-alerts.netlify.app"
assets=mp.PUBLISH_ASSETS+mp.GENERATED_ASSETS
def check_asset(pair):
 host,asset=pair;assert fetch(host,asset)==(root/asset).read_bytes(),("ASSET_DRIFT",host,asset);return asset
manifest=json.loads((root/"static-archive-manifest.json").read_text())
routes=["","en/","stats/open-data/","en/stats/open-data/"]
for city in sorted(manifest["per_city_months"]):
 for locale in ("","en/"):routes.append(locale+"stats/"+city+"/2026-11/")
def check_page(route):
 assert mp.semantic(fetch(base,route))==mp.semantic((root/route/"index.html").read_bytes()),("HTML_DRIFT",route);return route
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
 witnesses=list(pool.map(check_asset,[(host,f) for host in (base,immutable) for f in assets]))
 pages=list(pool.map(check_page,routes))
assert len(pages)==50 and pub.verify_published_locked(token,deployed)
(out/"postcheck.json").write_text(json.dumps({"status":"PASS","id":deployed,"assetsBothHosts":len(witnesses),"pages":len(pages),"archiveMonths":415,"sitemapUrls":manifest["sitemap_url_count"],"locked":True,"source":expected},indent=2))
print("MULTILINGUAL_PRODUCTION_POSTCHECK_PASS",len(witnesses),len(pages))
