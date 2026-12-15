"""Restore the verified production bundle and change only five Ask UI files."""
import hashlib,io,json,re,subprocess,sys,tarfile,zipfile
from pathlib import Path
src,previous,preview,new,old,proof=map(lambda x:Path(x).resolve(),sys.argv[1:7]);proof.mkdir(parents=True,exist_ok=True)
baseline="2e376fea1bb8c14c9332885f0497eff4779f231c";expected="49aa657f941bd61f182265d0b246b7ef8d368494"
version="20261215-multilingual1";p=src/"kyiv-air-alerts-grafana/pages-preview";root=src/"_site"
def sha(b):return hashlib.sha256(b).hexdigest()
def read(z,suffix):
 matches=[x for x in z.namelist() if x==suffix or x.endswith("/"+suffix)]
 assert len(matches)==1,suffix
 return z.read(matches[0])
def git(*a):return subprocess.check_output(["git","-C",str(src),*a],text=True).strip()
changed_source={"kyiv-air-alerts-grafana/pages-preview/"+f for f in ("index.html","ask-inline.mjs","ask-inline-core.mjs","ask-inline-calendar.mjs")}|{"kyiv-air-alerts-grafana/scripts/build_bilingual_html.py"}
assert git("rev-parse","HEAD")==expected
assert set(git("diff","--name-only",baseline,expected).splitlines())==changed_source
assert git("ls-remote","origin","refs/heads/site-prod").split()[0]==baseline
def inv(root):return {str(f.relative_to(root)):sha(f.read_bytes()) for f in root.rglob("*") if f.is_file()}
modules=("worker.mjs","core.mjs","interpreter.mjs","calendar.mjs","journal.mjs","attempts.mjs")
with zipfile.ZipFile(previous) as z:
 assert read(z,"candidate-commit.txt").decode().strip()==baseline
 rt=json.loads(read(z,"runtime/runtime-proof.json"));assert rt["status"]=="PROTECTED_PRODUCTION_JOURNAL_READY"
 assert rt["moduleSHA256"]=={f:sha((old/f).read_bytes()) for f in modules}
 a=json.loads(read(z,"archive.json"));assert a["candidateMonths"]==415 and a["cities"]==23
 raw=read(z,"verified-site.tar.gz");assert sha(raw)==read(z,"verified-site.sha256").decode().strip()
 assert not root.exists();root.mkdir()
 with tarfile.open(fileobj=io.BytesIO(raw),mode="r:gz") as t:
  seen=set()
  for m in t.getmembers():
   dst=(root/m.name).resolve();assert dst.is_relative_to(root.resolve()) and dst not in seen;seen.add(dst)
   if m.isdir():dst.mkdir(parents=True,exist_ok=True);continue
   assert m.isfile() and not m.issym() and not m.islnk()
   dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(t.extractfile(m).read())
 previous_files=inv(root)
 witness={}
 for line in read(z,"verified-site-files.sha256").decode().splitlines():
  m=re.fullmatch(r"([a-f0-9]{64})  \./(.+)",line);assert m
  witness[m[2]]=m[1]
 assert witness==previous_files
with zipfile.ZipFile(preview) as z:
 m=json.loads(read(z,"model.json"));assert m["status"]=="PASS" and m["calls"]==14 and len(m["rows"])==14 and all(x["status"]=="PASS" and x["plan"]==x["expected"] for x in m["rows"])
 assert {x["lang"] for x in m["rows"]}=={"uk","en","pl","cs","de","fr","es","ru"}
 u=json.loads(read(z,"multilingual.json"));assert u["status"]=="PASS" and u["checks"]==152
 b=json.loads(read(z,"browser/browser-proof.json"));assert b["status"]=="PASS" and b["checks"]==837
 w=json.loads(read(z,"worker-update.json"));assert w["status"]=="PREVIEW_WORKER_UPDATED"
 assert w["moduleSHA256"]=={f:sha((new/f).read_bytes()) for f in modules}
 # Preserve proof of the exact promoted model tests and code hashes.
 (proof/"preview-model.json").write_text(json.dumps(m,ensure_ascii=False))
 (proof/"preview-worker.json").write_text(json.dumps(w))
assert (root/"data.json").read_bytes()==(src/"kyiv-air-alerts-grafana/data/dashboard_data.json").read_bytes()
assert (p/"ask-inline-core.mjs").read_bytes()==(new/"core.mjs").read_bytes()
cal=(new/"calendar.mjs").read_text().replace("from './core.mjs'","from './ask-inline-core.mjs?v="+version+"'")
assert (p/"ask-inline-calendar.mjs").read_text()==cal
uk="ШІ розпізнає запит, показники розраховуються за даними сайту.";en="AI interprets questions; figures are calculated from site data."
u="Запитання можна ставити різними мовами; відповідь — мовою сайту. "+uk;e="You can ask questions in different languages; answers use the site language. "+en
client=(new/"client.mjs").read_text().replace(uk,u).replace(en,e).replace("from './ask-inline-core.mjs'","from './ask-inline-core.mjs?v="+version+"'").replace("from './ask-inline-calendar.mjs'","from './ask-inline-calendar.mjs?v="+version+"'")
assert (p/"ask-inline.mjs").read_text()==client
for f in ("ask-inline-core.mjs","ask-inline-calendar.mjs","ask-inline.mjs"):(root/f).write_bytes((p/f).read_bytes())
subprocess.run(["python3",str(src/"kyiv-air-alerts-grafana/scripts/build_bilingual_html.py"),"--source",str(p/"index.html"),"--output-dir",str(root)],check=True)
after=inv(root);assert set(after)==set(previous_files)
changed={f for f in after if after[f]!=previous_files[f]};assert changed=={"index.html","en/index.html","ask-inline.mjs","ask-inline-core.mjs","ask-inline-calendar.mjs"},changed
assert u in (root/"index.html").read_text() and e in (root/"en/index.html").read_text()
assert version in (root/"index.html").read_text() and version in (root/"en/index.html").read_text()
manifest=json.loads((root/"static-archive-manifest.json").read_text())
assert manifest["verified_full_months"]==415 and manifest["cities"]==23 and manifest["sitemap_url_count"]==984
assert manifest["source_sha256"]==sha((root/"historical-daily-kpi.json").read_bytes())
subprocess.run(["python3",str(src/"kyiv-air-alerts-grafana/scripts/verify_ask_data_release.py"),str(root),"--production"],check=True)
(proof/"files.json").write_text(json.dumps(after,sort_keys=True))
(proof/"bundle.json").write_text(json.dumps({"status":"PASS","source":expected,"previous":baseline,"changed":sorted(changed),"unchanged":len(after)-len(changed),"archiveMonths":415,"sitemapURLs":984,"dataUnchanged":True},indent=2))
print("MULTILINGUAL_EXACT_BUNDLE_PASS",len(changed),len(after)-len(changed))
