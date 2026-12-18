"""Reconstruct prior verified production site; replace tested Ask frontend only.
No deployment, network, branch push, database access or data mutation.
"""
import hashlib,io,json,re,subprocess,sys,tarfile,zipfile,shutil
from pathlib import Path
src,previous,live,proof,out=map(lambda p:Path(p).resolve(),sys.argv[1:6])
p=src/'kyiv-air-alerts-grafana/pages-preview';root=src/'_site'
sha=lambda b:hashlib.sha256(b).hexdigest()
def inv(root):return {str(f.relative_to(root)):sha(f.read_bytes()) for f in root.rglob('*') if f.is_file()}
def run(*a):return subprocess.check_output(a,text=True).strip()
def read(z,suffix):
 names=[x for x in z.namelist() if x==suffix or x.endswith('/'+suffix)]
 assert len(names)==1,suffix
 return z.read(names[0])
def build():
 subprocess.run(['python3',str(src/'kyiv-air-alerts-grafana/scripts/build_bilingual_html.py'),'--source',str(p/'index.html'),'--output-dir',str(root)],check=True)
with zipfile.ZipFile(previous) as z:
 a=json.loads(read(z,'archive.json'));assert a['candidateMonths']==415 and a['cities']==23
 raw=read(z,'verified-site.tar.gz');assert sha(raw)==read(z,'verified-site.sha256').decode().strip()
 root.mkdir();seen=set()
 with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as t:
  for m in t.getmembers():
   dst=(root/m.name).resolve();assert dst.is_relative_to(root.resolve()) and dst not in seen;seen.add(dst)
   if m.isdir():dst.mkdir(parents=True,exist_ok=True);continue
   assert m.isfile() and not m.issym() and not m.islnk()
   dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(t.extractfile(m).read())
 witness={}
 for line in read(z,'verified-site-files.sha256').decode().splitlines():
  m=re.fullmatch(r'([a-f0-9]{64})  \./(.+)',line);assert m;witness[m[2]]=m[1]
 assert witness==inv(root)
modules=('ask-inline-core.mjs','ask-inline-calendar.mjs','ask-inline.mjs')
for f in (*modules,'app.js'):shutil.copyfile(p/f,root/f)
build()
before=inv(root)
assert before==json.loads((live/'files.json').read_text()),'previous production files do not match exact accepted inventory'
# Exact tested assets, not an unreviewed rereading of source code.
version='20261218-episode-records1';route='review-ask-2026-12-14/'
changes={k:v for v,k in (l.split('  ',1) for l in (proof/'changed.txt').read_text().splitlines())}
with tarfile.open(proof/'preview-pages.tar.gz','r:gz') as t:
 for name in modules:
  choices=[x for x in t.getmembers() if x.name.removeprefix('./')==route+name]
  assert len(choices)==1 and choices[0].isfile()
  raw=t.extractfile(choices[0]).read();assert sha(raw)==changes[route+name]
  (p/name).write_bytes(raw);(root/name).write_bytes(raw)
index=p/'index.html';builder=src/'kyiv-air-alerts-grafana/scripts/build_bilingual_html.py'
for f in (index,builder):
 s=f.read_text();assert s.count('20261216-hybrid2')==1
 f.write_text(s.replace('20261216-hybrid2',version))
build()
after=inv(root)
assert set(before)==set(after)
changed={f for f in after if before[f]!=after[f]}
assert changed==set(modules)|{'index.html','en/index.html'},changed
assert not any('ТЕСТОВА ВЕРСІЯ' in (root/f).read_text() or 'TEST VERSION' in (root/f).read_text() for f in ('index.html','en/index.html'))
manifest=json.loads((root/'static-archive-manifest.json').read_text())
assert manifest['verified_full_months']==415 and manifest['cities']==23 and manifest['sitemap_url_count']==984
assert manifest['source_sha256']==sha((root/'historical-daily-kpi.json').read_bytes())
subprocess.run(['python3',str(src/'kyiv-air-alerts-grafana/scripts/verify_ask_data_release.py'),str(root),'--production'],check=True)
source_changes={str(p.relative_to(src)/f) for f in modules}|{str(index.relative_to(src)),str(builder.relative_to(src))}
assert set(run('git','-C',str(src),'diff','--name-only').splitlines())==source_changes
out.mkdir(parents=True,exist_ok=True)
(out/'bundle.json').write_text(json.dumps({'status':'PREPARED_NOT_PUBLISHED','changed':sorted(changed),'unchanged':len(before)-len(changed),'archive_months':415,'sitemap_urls':984,'source_changes':sorted(source_changes)},indent=2))
(out/'files.json').write_text(json.dumps(after,sort_keys=True))
print('EXACT_UNPUBLISHED_PRODUCTION_BUNDLE_PASS',len(changed),len(before)-len(changed))
