import hashlib,json,sys
from pathlib import Path
site,receipt,runtime,out=map(Path,sys.argv[1:5]);assets=Path(__file__).parent
proof=json.loads((runtime/"model.json").read_text());worker=json.loads((runtime/"worker-update.json").read_text())
assert proof["status"]=="PASS" and proof["calls"]==5
assert worker["status"]=="PREVIEW_WORKER_UPDATED" and worker["routeUnchanged"] is True and worker["newResources"]==0
for f in ("worker.mjs","calendar.mjs","interpreter.mjs"):assert hashlib.sha256((assets/f).read_bytes()).hexdigest()==worker["moduleSHA256"][f],f
record=next(x for x in proof["records"] if x["id"]=="exact")
assert record["effective"]["from"]=="2026-12-01" and record["effective"]["to"]=="2026-12-13" and "59 повітряних тривог" in record["answer"]
target=site/"review-ask-2026-12-14"
assert hashlib.sha256((target/"ask-inline-core.mjs").read_bytes()).hexdigest()==worker["moduleSHA256"]["core.mjs"]
client=(assets/"client.mjs").read_text()
cal=(assets/"calendar.mjs").read_text()
assert cal.count("from './core.mjs'")==1
(target/"ask-inline-calendar.mjs").write_text(cal.replace("from './core.mjs'","from './ask-inline-core.mjs'"))
(target/"ask-inline.mjs").write_text(client)
for f in (target/"index.html",target/"en/index.html"):
 h=f.read_text();old='src="ask-inline.mjs?v=20261215-live1"';assert h.count(old)==1
 f.write_text(h.replace(old,'src="ask-inline.mjs?v=20261215-month-fix1"'))
old=json.loads(receipt.read_text())["files"];new={str(p.relative_to(site)):hashlib.sha256(p.read_bytes()).hexdigest() for p in site.rglob("*") if p.is_file()}
prefix="review-ask-2026-12-14/"
changed={f for f in old.keys()&new.keys() if old[f]!=new[f]};added=new.keys()-old.keys();removed=old.keys()-new.keys()
assert changed=={prefix+f for f in ("index.html","en/index.html","ask-inline.mjs")},changed
assert added=={prefix+"ask-inline-calendar.mjs"} and not removed,(added,removed)
out.mkdir(parents=True,exist_ok=True)
(out/"changed-sha256.txt").write_text("".join(new[f]+"  "+f+"\n" for f in sorted(changed|added)))
(out/"receipt.json").write_text(json.dumps({"status":"PASS","modelProof":16860395170,"priorPagesArtifact":16815782228,"changed":sorted(changed),"added":sorted(added),"unchanged":len(old)-len(changed),"production":False,"liveHumanQueryVerified":False},indent=2))
print("ASK_MONTH_PAGES_DIFF_PASS",len(old)-len(changed),"unchanged")
