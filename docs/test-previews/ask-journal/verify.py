"""Re-publish exact verified journal candidate on the established Pages branch.
No Worker, production, Netlify, Neon, or data writes."""
import hashlib,io,json,sys,tarfile,zipfile
from pathlib import Path
archive,proof_archive,prior_receipt,site,out=map(Path,sys.argv[1:6])
site.mkdir(parents=True);out.mkdir(parents=True)
with zipfile.ZipFile(proof_archive) as z:
 native=json.loads(z.read("native-proof.json"))
 runtime=json.loads(z.read("runtime-proof.json"))
 neg=json.loads(z.read("negative-proof.json"))
 browser=json.loads(z.read("browser/browser-proof.json"))
 patch=json.loads(z.read("page-patch.json"))
 cfg=json.loads(z.read("config.json"))
 checks=z.read("changed-sha256.txt")
 assert native["status"]=="PASS" and native["checks"]==18 and native["empty"] is True and native["realModelCalls"]==0
 assert runtime["status"]=="JOURNAL_PREVIEW_CONFIG_PASS" and runtime["nativeD1"] is True and runtime["schedule"]=="17 3 * * *" and runtime["scheduleConfigured"] is True and runtime["scheduledEventObserved"] is False
 assert runtime["noticeRequired"] is True and runtime["noPublicRead"] is True and runtime["modelCalls"]==0
 assert neg["status"]=="PASS" and neg["realModelCalls"]==0
 assert browser["status"]=="PASS" and browser["checks"]==289 and len(browser["results"])==4 and browser["realModelCalls"]==0
 assert cfg["endpoint"]==runtime["endpoint"]=="https://air-alerts-ask-journal-preview.fototransistor.workers.dev/interpret"
 assert cfg["origin"]=="https://olegbalakin-cmyk.github.io" and cfg["dataUrl"]=="data.json"
with zipfile.ZipFile(archive) as z:
 names=[n for n in z.namelist() if n.endswith(".tar")]
 assert len(names)==1
 with tarfile.open(fileobj=io.BytesIO(z.read(names[0]))) as t:
  seen=set()
  for m in t.getmembers():
   p=(site/m.name).resolve();assert p.is_relative_to(site.resolve()) and p not in seen;seen.add(p)
   if m.isdir():p.mkdir(parents=True,exist_ok=True);continue
   assert m.isfile() and not m.issym() and not m.islnk()
   p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(t.extractfile(m).read())
old=json.loads(prior_receipt.read_text())["files"]
new={str(p.relative_to(site)):hashlib.sha256(p.read_bytes()).hexdigest() for p in site.rglob("*") if p.is_file()}
assert old.keys()==new.keys() and len(new)==1989
changed={f for f in old if old[f]!=new[f]}
expected={"review-ask-2026-12-14/"+f for f in ("index.html","en/index.html","ask-inline.mjs","ask-inline-core.mjs","ask-inline.css","ask-inline-config.json")}
assert changed==expected==set(patch["changed"])
assert patch["unchanged"]==1983
assert checks.decode()=="".join(new[f]+"  "+f+"\n" for f in sorted(changed))
assert json.loads((site/"review-ask-2026-12-14/ask-inline-config.json").read_text())==cfg
for rel,text in [("index.html","90 днів"),("en/index.html","90 days")]:
 h=(site/"review-ask-2026-12-14"/rel).read_text()
 assert text in h and "20261215-journal1" in h
(out/"changed-sha256.txt").write_bytes(checks)
(out/"receipt.json").write_text(json.dumps({"status":"PASS","nativeChecks":18,"browserChecks":289,"priorFilesUnchanged":1983,"changedFiles":6,"sourceRun":49519786548,"candidateArtifact":16868441904,"proofArtifact":16869340362,"realModelCalls":0,"production":False},indent=2))
print("ASK_JOURNAL_EXACT_VERIFIED_PAGES_BUNDLE_PASS",len(changed),len(new)-len(changed))
