"""Patch a verified preview artifact, preserving random examples and unrelated pages."""
import hashlib,io,json,sys,tarfile,zipfile
from pathlib import Path
archive,site,src,out=map(Path,sys.argv[1:5])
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
def hashes():return {str(p.relative_to(site)):hashlib.sha256(p.read_bytes()).hexdigest() for p in site.rglob("*") if p.is_file()}
before=hashes()
root=site/"review-ask-2026-12-14"
version="20261215-weekday-history1"
for rel in ("index.html","en/index.html"):
 p=root/rel;s=p.read_text();needle='src="ask-inline.mjs?v=20261215-examples1"'
 assert s.count(needle)==1,rel
 p.write_text(s.replace(needle,'src="ask-inline.mjs?v='+version+'"'))
p=root/"ask-inline.mjs";s=p.read_text()
assert s.count("20261215-multilingual1")==2
s=s.replace("20261215-multilingual1",version)
for a,b in (
 ("Не вдалося розпізнати запит. Спробуйте переформулювати його.","Уточніть місто, показник (кількість тривог або час під тривогою) та, за потреби, період."),
 ("Could not interpret the question. Try rephrasing it.","Specify the city, metric (alert count or time under alert), and a period if needed.")):
 assert s.count(a)==1,a;s=s.replace(a,b)
assert "pickTwo(EXAMPLES)" in s and "exampleButtons" in s
p.write_text(s)
(root/"ask-inline-core.mjs").write_bytes((src/"core.mjs").read_bytes())
s=(src/"calendar.mjs").read_text()
assert s.count("from './core.mjs'")==1
(root/"ask-inline-calendar.mjs").write_text(s.replace("from './core.mjs'","from './ask-inline-core.mjs?v="+version+"'"))
after=hashes();assert before.keys()==after.keys()
changed={f for f in before if before[f]!=after[f]}
assert changed=={"review-ask-2026-12-14/"+f for f in ("index.html","en/index.html","ask-inline.mjs","ask-inline-core.mjs","ask-inline-calendar.mjs")},changed
out.mkdir(parents=True,exist_ok=True)
(out/"changed-sha256.txt").write_text("".join(after[f]+"  "+f+"\n" for f in sorted(changed)))
(out/"preview-patch.json").write_text(json.dumps({"status":"PASS","sourceArtifact":16899228542,"changed":sorted(changed),"unchanged":len(before)-len(changed),"randomExamplesPreserved":True,"production":False},indent=2))
print("ASK_WEEKDAY_PREVIEW_PATCH_PASS",len(changed),len(before)-len(changed))
