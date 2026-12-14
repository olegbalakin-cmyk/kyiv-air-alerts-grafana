"""Verify the runtime and browser evidence, patch only the Ask Data preview, retain all other bytes."""
import hashlib,json,sys
from pathlib import Path
from release_gate import check_release
site,receipt,runtime,ui,out=map(Path,sys.argv[1:6])
r=json.loads((runtime/"browser-route-proof.json").read_text())
c=json.loads((runtime/"configuration-proof.json").read_text())
cfg=json.loads((runtime/"config.json").read_text())
proof=json.loads((ui/"proof.json").read_text())
assert r["status"]=="PROTECTED_ENDPOINT_PASS" and r["realModelCalls"]==0
assert r["checks"]["missingToken"]["status"]==400 and r["checks"]["invalidToken"]["status"]==403
assert c["status"]=="CONFIGURATION_ONLY" and c["widgetMode"]=="managed"
assert c["route"]=={"enabled":True,"previews_enabled":False}
assert cfg["endpoint"]==c["endpoint"]=="https://air-alerts-ask-data-preview.fototransistor.workers.dev/interpret"
assert cfg["origin"]=="https://olegbalakin-cmyk.github.io" and cfg["dataUrl"]=="data.json"
assert cfg["siteKey"]!="0xLOCALMOCKTESTKEY123456789" and cfg["mode"]=="live"
assert proof["status"]=="PASS" and proof["checks"]==105 and proof["realModelCalls"]==0
import subprocess
target=site/"review-ask-2026-12-14"
subprocess.run([sys.executable,str(Path(__file__).parent/"patch-ui.py"),str(target),str(runtime/"config.json")],check=True)
check_release(target)
old=json.loads(receipt.read_text())["files"]
new={str(p.relative_to(site)):hashlib.sha256(p.read_bytes()).hexdigest() for p in site.rglob("*") if p.is_file()}
prefix="review-ask-2026-12-14/"
changed={f for f in old.keys()&new.keys() if old[f]!=new[f]}
added=new.keys()-old.keys();removed=old.keys()-new.keys()
expected={prefix+f for f in ("index.html","en/index.html","app.js","ask-inline.css","ask-inline.mjs")}
assert changed==expected,changed
assert added=={prefix+"ask-inline-config.json"},added
assert removed=={prefix+"ask-inline-fixture.json"},removed
out.mkdir(parents=True,exist_ok=True)
(out/"changed-sha256.txt").write_text("".join(new[f]+"  "+f+"\n" for f in sorted(changed|added)))
(out/"receipt.json").write_text(json.dumps({"status":"PASS","changed":sorted(changed),"added":sorted(added),"removed":sorted(removed),"unchanged":len(old)-len(changed)-len(removed),"runtimeProof":16813783235,"uiProof":16813438817,"sourcePagesArtifact":16815310510,"liveHumanQueryVerified":False,"production":False,"realModelCalls":0},indent=2)+"\n")
print("ASK_PROTECTED_PAGES_DIFF_PASS",len(old)-len(changed)-len(removed),"unchanged; live configuration only")
