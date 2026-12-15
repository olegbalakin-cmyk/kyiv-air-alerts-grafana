import hashlib,io,json,sys,tarfile,urllib.request,zipfile
from pathlib import Path
archive,site,receipt=map(Path,sys.argv[1:4])
site.mkdir(parents=True,exist_ok=True)
assert not any(site.iterdir())
with zipfile.ZipFile(archive) as z:
 names=[n for n in z.namelist() if n.endswith(".tar")]
 assert len(names)==1
 with tarfile.open(fileobj=io.BytesIO(z.read(names[0]))) as t:
  for m in t.getmembers():
   p=(site/m.name).resolve()
   assert p.is_relative_to(site.resolve())
   if m.isdir():p.mkdir(parents=True,exist_ok=True);continue
   assert m.isfile() and not m.issym() and not m.islnk()
   p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(t.extractfile(m).read())
base="https://olegbalakin-cmyk.github.io/kyiv-air-alerts-grafana/"
witnesses=["index.html","styles.css","ask/index.html","en/ask/index.html","air-alerts-duration-test.html","review-2026-12-04/index.html","review-2026-12-04/en/index.html","review-2026-12-04/app.js","review-2026-12-04/data.json","review-ask-2026-12-14/index.html","review-ask-2026-12-14/en/index.html","review-ask-2026-12-14/app.js","review-ask-2026-12-14/ask-inline.mjs","review-ask-2026-12-14/ask-inline.css","review-ask-2026-12-14/ask-inline-config.json","review-ask-2026-12-14/ask-inline-calendar.mjs","review-ask-2026-12-14/ask-inline-core.mjs"]
for rel in witnesses:
 with urllib.request.urlopen(urllib.request.Request(base+rel,headers={"Cache-Control":"no-cache","User-Agent":"AskInlinePreview/1.0"}),timeout=30) as f:
  assert f.geturl().startswith(base)
  assert f.read()==(site/rel).read_bytes(),"Existing Pages drift: "+rel
assert (site/"review-ask-2026-12-14/index.html").is_file()
files={str(p.relative_to(site)):hashlib.sha256(p.read_bytes()).hexdigest() for p in site.rglob("*") if p.is_file()}
receipt.write_text(json.dumps({"source_artifact":16867872741,"witnesses":witnesses,"files":files},indent=2))
print("PRIOR_PAGES_EXACT_ARTIFACT_PASS",len(files),len(witnesses))
