"""Add two tested historical-statistics preview pages without replacing existing Pages files.
Only documented existing preview paths are read. No credentials in website output.
"""
import json, os, re, subprocess, sys, urllib.parse, urllib.request, urllib.error, zipfile
from pathlib import Path
import hashlib, shutil
root=Path(sys.argv[1]); artifact=Path(sys.argv[2]); receipt=Path(sys.argv[3])
root.mkdir(parents=True,exist_ok=True)
base="https://olegbalakin-cmyk.github.io/kyiv-air-alerts-grafana/"
repo="olegbalakin-cmyk/kyiv-air-alerts-grafana"
def api(path):
 p=subprocess.run(["gh","api",path],capture_output=True,text=True)
 if p.returncode: raise RuntimeError("Pages metadata unavailable: "+path)
 return json.loads(p.stdout)
def get(rel):
 req=urllib.request.Request(base+rel,headers={"User-Agent":"AskDataPreviewPreservation/1.0","Cache-Control":"no-cache"})
 try:
  with urllib.request.urlopen(req,timeout=25) as x:
   if not x.geturl().startswith(base):raise RuntimeError("unexpected redirect")
   data=x.read(50_000_001)
   if len(data)>50_000_000:raise RuntimeError("unexpectedly large file")
   return data
 except urllib.error.HTTPError as e:
  if e.code==404:return None
  raise
pages=api("repos/"+repo+"/pages")
assert pages.get("build_type")=="workflow","Existing Pages source is not GitHub Actions; do not change configuration"
assert pages.get("html_url","").rstrip("/")+"/"==base,"Unexpected Pages URL"
assert not pages.get("cname"),"Unexpected custom domain"
deploys=api("repos/"+repo+"/deployments?environment=github-pages&per_page=20")
previous=None
for d in deploys:
 statuses=api("repos/"+repo+"/deployments/"+str(d["id"])+"/statuses")
 if statuses and statuses[0]["state"]=="success":
  previous=d
  break
# Retain a known earlier static preview without touching production Netlify.
# If a previous deployment is not identifiable, stop rather than replacing unknown content.
old=get("")
preserved={}
if old is not None:
 assert previous,"Existing site has no identified successful deployment"
 oldref=previous.get("ref","")
 oldsha=previous.get("sha","")
 assert re.fullmatch(r"[a-f0-9]{40}",oldsha),"Previous deployment SHA missing"
 assert oldref in ("multicity-wip-2026-09-16","refs/heads/multicity-wip-2026-09-16","research/ask-data-mvp-20261214","refs/heads/research/ask-data-mvp-20261214") or oldref==oldsha,"Unrecognized Pages deployment; do not overwrite"
 # Prefer the exact previous Pages artifact, when it has not expired.
 # This preserves all files, including unlinked assets, with no need to crawl.
 runs=api("repos/"+repo+"/actions/runs?head_sha="+oldsha+"&status=success&per_page=30").get("workflow_runs",[])
 recovered=False
 for run in runs:
  if run.get("name") not in ("Deploy multicity preview to GitHub Pages","Ask data - publish tested Pages preview"):continue
  arts=api("repos/"+repo+"/actions/runs/"+str(run["id"])+"/artifacts?per_page=100").get("artifacts",[])
  for a in arts:
   if a.get("name")!="github-pages" or a.get("expired"):continue
   archive=root.parent/"previous-pages.zip"
   with archive.open("wb") as f:subprocess.run(["gh","api","repos/"+repo+"/actions/artifacts/"+str(a["id"])+"/zip"],stdout=f,check=True)
   import tarfile, io
   with zipfile.ZipFile(archive) as z:
    names=[n for n in z.namelist() if n.endswith(".tar")]
    if len(names)!=1:continue
    with tarfile.open(fileobj=io.BytesIO(z.read(names[0]))) as tar:
     for m in tar.getmembers():
      if m.isdir():continue
      assert m.isfile() and not m.issym() and not m.islnk(),"unsafe old Pages artifact"
      dst=(root/m.name).resolve()
      assert dst.is_relative_to(root.resolve())
      dst.parent.mkdir(parents=True,exist_ok=True)
      dst.write_bytes(tar.extractfile(m).read())
   if (root/"index.html").is_file() and (root/"index.html").read_bytes()==old:
    recovered=True;break
   shutil.rmtree(root);root.mkdir()
  if recovered:break
 if not recovered:
  # Recover only a known legacy preview whose publishing recipe can be checked.
  workflow=api("repos/"+repo+"/contents/.github/workflows/pages-preview.yml?ref="+oldsha)
  import base64
  recipe=base64.b64decode(workflow["content"]).decode()
  assert "Deploy multicity preview to GitHub Pages" in recipe
  assert "ref: multicity-wip-2026-09-16" in recipe
  assert "Assemble preview site" in recipe
  assert "uses: actions/upload-pages-artifact@" in recipe
  # The old workflow uses a flat _site. Recognize each output path in its recipe.
  allowed={"index.html","styles.css","app.js","features.json","explorations-test.html","explorations-test-data.json","share-card.png","threat-mix-test.html","kyiv-threat-mix-data.json","data.json",".nojekyll"}
  outputs=set(re.findall(r"_site/([A-Za-z0-9._/-]+)",recipe))
  assert outputs and outputs<=allowed,("Unknown old output paths",sorted(outputs-allowed))
  assert {"index.html","styles.css","app.js","data.json"}<=outputs
  # Require the old root to match a known preview HTML template, not just its URL.
  oldsource=api("repos/"+repo+"/contents/kyiv-air-alerts-grafana/pages-preview/index.html?ref="+oldsha)
  assert base64.b64decode(oldsource["content"])==old,"Previous public HTML differs from exact legacy template; refusing replacement"
  for rel in sorted(outputs-{".nojekyll"}):
   data=old if rel=="index.html" else get(rel)
   if data is None:
    assert rel=="threat-mix-test.html","Missing existing file: "+rel
    continue
   (root/rel).write_bytes(data)
 for f in root.rglob("*"):
  if f.is_file():preserved[str(f.relative_to(root))]=hashlib.sha256(f.read_bytes()).hexdigest()
else:
 assert not previous,"Previously deployed Pages is unavailable; refusing replacement"
 # A Pages site configured for Actions but not yet published has no old files.
# Earlier accepted December previews may be outside the legacy flat file list.
# Preserve the standalone prototype directly; require the entire old review bundle
# to have been recovered if that review is still served.
duration=get("air-alerts-duration-test.html")
if duration is not None:
 (root/"air-alerts-duration-test.html").write_bytes(duration)
 preserved["air-alerts-duration-test.html"]=hashlib.sha256(duration).hexdigest()
review=get("review-2026-12-04/index.html")
if review is not None:
 old_review=root/"review-2026-12-04/index.html"
 if not old_review.is_file():
  # Reconstruct the frozen review using its exact accepted control/candidate revisions.
  # Verify the original independently recorded published hashes against both the
  # reconstructed bytes and the currently served review before preserving it.
  review_bundle=Path(sys.argv[4])
  expected=Path(sys.argv[5])
  assert review_bundle.is_dir() and expected.is_file()
  rows=[]
  for line in expected.read_text().splitlines():
   parts=line.split(maxsplit=1)
   if len(parts)!=2:continue
   digest,rel=parts[0],parts[1].strip().lstrip("*")
   if not rel.startswith("review-2026-12-04/"):continue
   assert re.fullmatch(r"[a-f0-9]{64}",digest)
   relative=rel.removeprefix("review-2026-12-04/")
   f=(review_bundle/relative).resolve()
   assert f.is_relative_to(review_bundle.resolve()) and f.is_file()
   actual=hashlib.sha256(f.read_bytes()).hexdigest()
   assert actual==digest,"Frozen review reconstruction differs: "+rel
   live=review if relative=="index.html" else get(rel)
   assert live is not None and hashlib.sha256(live).hexdigest()==digest,"Currently published review differs: "+rel
   rows.append(rel)
  assert len(rows)>=9,"Insufficient original review witnesses"
  shutil.copytree(review_bundle,root/"review-2026-12-04")
  print("DECEMBER_REVIEW_RECONSTRUCTED",len(rows),"independent live/hash witnesses")
 assert old_review.is_file() and old_review.read_bytes()==review,"Existing December review was not recovered in full; stop without deployment"
 for f in (root/"review-2026-12-04").rglob("*"):
  if f.is_file():preserved[str(f.relative_to(root))]=hashlib.sha256(f.read_bytes()).hexdigest()
 print("DECEMBER_REVIEW_PRESERVED")
else:
 print("DECEMBER_REVIEW_NOT_CURRENTLY_SERVED")
print("DURATION_PREVIEW_PRESENT",duration is not None)
with zipfile.ZipFile(artifact) as z:
 proof=json.loads(z.read("proof.json"))
 assert proof["status"]=="PASS" and proof["checks"]==103 and proof["modelCalls"]==0 and proof["publicDeployment"] is False
 assert proof["source"]=="32db3eacac791c0dff3ad53170b613552e45dda3"
 for route,lang in [("ask","uk"),("en/ask","en")]:
  html=z.read("site/"+route+"/index.html").decode()
  assert 'name="robots" content="noindex,nofollow"' in html
  assert '"mode":"preview"' in html and 'manualPanel' not in html and 'CLOUDFLARE_API_TOKEN' not in html
  assert 'lang="'+lang+'"' in html
  # Keep dashboard and archive destinations on the official site; language links
  # must account for the GitHub project site's repository-name path prefix.
  prefix="/kyiv-air-alerts-grafana"
  html=html.replace('href="/ask/"','href="'+prefix+'/ask/"').replace('href="/en/ask/"','href="'+prefix+'/en/ask/"')
  html=html.replace('href="/"','href="https://ukraine-air-alerts.netlify.app/"').replace('href="/en/"','href="https://ukraine-air-alerts.netlify.app/en/"')
  dst=root/route/"index.html"
  assert not dst.exists() or '"mode":"preview"' in dst.read_text(),"existing route is not our preview"
  dst.parent.mkdir(parents=True,exist_ok=True);dst.write_text(html,encoding="utf-8")
(root/".nojekyll").touch()
# Preserve old files exactly; only our own routes can change.
for rel,digest in preserved.items():
 if rel in ("ask/index.html","en/ask/index.html"):continue
 assert hashlib.sha256((root/rel).read_bytes()).hexdigest()==digest
if not (root/"index.html").exists():
 (root/"index.html").write_text('<!doctype html><meta charset="utf-8"><meta name="robots" content="noindex,nofollow"><title>Air alerts preview</title><p><a href="ask/">Запитати дані</a> · <a href="en/ask/">Ask the data</a></p>')
receipt.write_text(json.dumps({"status":"PASS","pages_url":base,"preserved_files":preserved,"previous_deployment":previous["id"] if previous else None,"source_artifact":16806496311,"routes":["ask/","en/ask/"],"production_changes":False,"model_calls":0},indent=2)+"\n")
print("PAGES_PREPARED",len(preserved),"existing files retained; 2 tested routes")
