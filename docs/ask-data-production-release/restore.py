"""Recover the exact browser-tested static bundle, reject all unverified paths."""
import hashlib,io,json,sys,tarfile,zipfile
from pathlib import Path
archive,src,out=map(Path,sys.argv[1:4])
root=src/"_site";root.mkdir();out.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(archive) as z:
 def read(suffix):
  m=[n for n in z.namelist() if n.endswith(suffix)]
  assert len(m)==1,suffix
  return z.read(m[0])
 assert read("/proof/candidate-commit.txt").decode().strip()=="7884021465e55b8b0189008001c835f73a3d8ae8"
 assert read("/proof/candidate-tree.txt").decode().strip()=="87e11647cc371680b3941fcf1066d2b67720be01"
 proof=json.loads(read("/proof/ask-browser/proof.json"))
 assert proof["status"]=="PASS" and proof["checks"]==121 and proof["realModelCalls"]==0 and len(proof["results"])==4
 old=json.loads(read("tmp/combined-browser-proof/report.json"))
 assert old["verdict"]=="PASS" and old["cities"]==23 and len(old["cases"])==138 and not old["js_errors"] and not old["missing_assets"]
 runtime=json.loads(read("/runtime/runtime-proof.json"));assert runtime["status"]=="PRODUCTION_CONFIG_ONLY" and not runtime["billingMutation"] and not runtime["previewMutation"]
 assert json.loads(read("/runtime/browser-route-proof.json"))["status"]=="PROTECTED_ENDPOINT_PASS"
 raw=read("/proof/verified-site.tar.gz")
 digest=hashlib.sha256(raw).hexdigest();assert digest==read("/proof/verified-site.sha256").decode().strip()
 with tarfile.open(fileobj=io.BytesIO(raw),mode="r:gz") as t:
  seen=set()
  for m in t.getmembers():
   dst=(root/m.name).resolve()
   assert dst.is_relative_to(root.resolve()) and dst not in seen
   seen.add(dst)
   if m.isdir():dst.mkdir(parents=True,exist_ok=True);continue
   assert m.isfile() and not m.issym() and not m.islnk()
   dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(t.extractfile(m).read())
assert sum(p.is_file() for p in root.iterdir())==27
frontend=src/"kyiv-air-alerts-grafana/pages-preview"
for f in ("app.js","styles.css","ask-inline.mjs","ask-inline-core.mjs","ask-inline-calendar.mjs","ask-inline.css","ask-inline-config.json","kpi-range.js","weekday-distribution.js","weekday-ui.js","weekday-dayparts.json","active-23-provisional.js","active-23-chart-overlay.js","googlee4178c8bc4038601.html"):
 assert (root/f).read_bytes()==(frontend/f).read_bytes(),f
assert (root/"data.json").read_bytes()==(src/"kyiv-air-alerts-grafana/data/dashboard_data.json").read_bytes()
h=json.loads((root/"historical-daily-kpi.json").read_text())
d=json.loads((root/"data.json").read_text())
assert h["meta"]["verified_count"]==23 and h["meta"]["release_manifest_sha256"]==d["meta"]["publication_authority"]["release_manifest_sha256"]
(out/"candidate-proof.json").write_text(json.dumps({"status":"PASS","candidate":"7884021465e55b8b0189008001c835f73a3d8ae8","artifactId":16860733329,"bundleSHA256":digest,"askBrowserChecks":121,"existingChartCases":138,"cities":23},indent=2))
print("ASK_EXACT_TESTED_PRODUCTION_BUNDLE_PASS",digest)
