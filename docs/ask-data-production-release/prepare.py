"""Verify the frozen preview and stage only its exact accepted Ask Data frontend.
Production data and chart code are not copied from the preview."""
import hashlib,io,json,re,shutil,sys,tarfile,zipfile
from pathlib import Path
src,preview,archive,monthproof,worker,assets=map(Path,sys.argv[1:7])
proof=json.loads((monthproof/"model.json").read_text())
deployment=json.loads((monthproof/"worker-update.json").read_text())
assert proof["status"]=="PASS" and proof["calls"]==5
assert deployment["status"]=="PREVIEW_WORKER_UPDATED"
record=next(x for x in proof["records"] if x["id"]=="exact")
assert record["plan"]["op"]=="total" and "59 повітряних тривог" in record["answer"]
worker.mkdir(parents=True);assets.mkdir(parents=True)
files=("index.html","en/index.html","app.js","ask-inline.css","ask-inline.mjs","ask-inline-core.mjs","ask-inline-calendar.mjs")
with zipfile.ZipFile(archive) as z:
 names=[n for n in z.namelist() if n.endswith(".tar")]
 assert len(names)==1
 with tarfile.open(fileobj=io.BytesIO(z.read(names[0]))) as t:
  for f in files:
   matches=[m for m in t.getmembers() if m.name.lstrip("./")=="review-ask-2026-12-14/"+f]
   assert len(matches)==1 and matches[0].isfile(),f
   dst=assets/f;dst.parent.mkdir(parents=True,exist_ok=True)
   dst.write_bytes(t.extractfile(matches[0]).read())
ref=preview/"docs/test-previews/ask-live/month-fix"
for f in ("worker.mjs","calendar.mjs","interpreter.mjs"):shutil.copyfile(ref/f,worker/f)
shutil.copyfile(assets/"ask-inline-core.mjs",worker/"core.mjs")
for f,digest in deployment["moduleSHA256"].items():
 assert hashlib.sha256((worker/f).read_bytes()).hexdigest()==digest,f
assert (assets/"ask-inline.mjs").read_bytes()==(ref/"client.mjs").read_bytes()
assert (assets/"ask-inline-calendar.mjs").read_text()==(ref/"calendar.mjs").read_text().replace("from './core.mjs'","from './ask-inline-core.mjs'")
print("ASK_EXACT_ACCEPTED_MODULES_PASS")
