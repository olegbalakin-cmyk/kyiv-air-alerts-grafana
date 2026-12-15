import os,shutil
"""Restore the verified production bundle and change only five Ask UI files."""
import hashlib,io,json,re,subprocess,sys,tarfile,zipfile
from pathlib import Path
src,previous,preview,new,old,proof=map(lambda x:Path(x).resolve(),sys.argv[1:7]);proof.mkdir(parents=True,exist_ok=True)
baseline=os.environ["BASELINE"];expected=os.environ["SOURCE"]
version="20261215-clarification1";p=src/"kyiv-air-alerts-grafana/pages-preview";root=src/"_site"
def sha(b):return hashlib.sha256(b).hexdigest()
def read(z,suffix):
 matches=[x for x in z.namelist() if x==suffix or x.endswith("/"+suffix)]
 assert len(matches)==1,suffix
 return z.read(matches[0])
def git(*a):return subprocess.check_output(["git","-C",str(src),*a],text=True).strip()
changed_source={"kyiv-air-alerts-grafana/pages-preview/"+f for f in ("index.html","ask-inline.mjs","ask-inline-core.mjs","ask-inline-calendar.mjs")}

assert git('rev-parse','HEAD')==baseline
assert git('ls-remote','origin','refs/heads/site-prod').split()[0]==baseline
def inv(root):return {str(f.relative_to(root)):sha(f.read_bytes()) for f in root.rglob("*") if f.is_file()}
modules=("worker.mjs","core.mjs","interpreter.mjs","calendar.mjs","journal.mjs","attempts.mjs")
with zipfile.ZipFile(previous) as z:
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

t=proof.parent
for f in ("ask-inline-core.mjs","ask-inline-calendar.mjs","ask-inline.mjs"):shutil.copyfile(p/f,root/f)
def build():
 subprocess.run(["python3",str(src/"kyiv-air-alerts-grafana/scripts/build_bilingual_html.py"),"--source",str(p/"index.html"),"--output-dir",str(root)],check=True)
build()
previous_files=inv(root)
assert previous_files==json.loads((t/'accepted/files.json').read_text()),'Previous site drift'
assert json.loads((t/'accepted/worker-promote.json').read_text())['moduleSHA256']=={f:sha((old/f).read_bytes()) for f in modules}
with zipfile.ZipFile(preview) as z:
 m=json.loads(read(z,'model.json'));assert m['status']=='PASS' and m['calls']==len(m['rows'])==6 and all(x['plan']==x['expected'] for x in m['rows'])
 for key,n in [('browser/browser-proof',1225),('context',92),('weekday',578),('multilingual',152),('ordinal',1330)]:
  a=json.loads(read(z,key+'.json'));assert a['status']=='PASS' and a['checks']==n
 assert json.loads(read(z,'worker-update.json'))['moduleSHA256']=={f:sha((new/f).read_bytes()) for f in modules}
 for f in ('ask-inline-core.mjs','ask-inline-calendar.mjs','ask-inline.mjs'):
  (p/f).write_bytes(read(z,'frontend/'+f))
uk="ШІ розпізнає запит, показники розраховуються за даними сайту.";en="AI interprets questions; figures are calculated from site data."
u="Запитання можна ставити різними мовами; відповідь — мовою сайту. "+uk;e="You can ask questions in different languages; answers use the site language. "+en

client=(p/'ask-inline.mjs').read_text()
assert client.count(uk)==client.count(en)==1 and 'pickTwo(EXAMPLES)' in client
(p/'ask-inline.mjs').write_text(client.replace(uk,u).replace(en,e))
index=p/'index.html';x=index.read_text();assert x.count('20261215-multilingual1')==1
index.write_text(x.replace('20261215-multilingual1',version))
assert (p/'ask-inline-core.mjs').read_bytes()==(new/'core.mjs').read_bytes()
assert (p/'ask-inline-calendar.mjs').read_text()==(new/'calendar.mjs').read_text().replace("from './core.mjs'","from './ask-inline-core.mjs?v="+version+"'")
subprocess.run(['git','-C',str(src),'add','--',*sorted(changed_source)],check=True)
assert set(git('diff','--cached','--name-only').splitlines())==changed_source
subprocess.run(['git','-C',str(src),'commit','-m','Release verified contextual Ask frontend [skip netlify]'],check=True)
expected=git('rev-parse','HEAD')
with open(os.environ['GITHUB_ENV'],'a') as h:h.write('SOURCE='+expected+'\n')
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


def patch(file,a,b):
 path=Path(__file__).parent/file
 x=path.read_text();assert x.count(a)==1,a
 path.write_text(x.replace(a,b))
patch('publish.py','expected="49aa657f941bd61f182265d0b246b7ef8d368494"','expected=os.environ["SOURCE"]')
patch('publish.py','6b2141533b72e90484b5f91f','6b2148e295f518fca04df7a4')
patch('live_smoke.py','20261215-multilingual1',version)
patch('runtime.py','=={"core.mjs","interpreter.mjs","calendar.mjs"}','==set(modules)')
patch('runtime.py','"journalUnchanged":True','"journalBindingUnchanged":True')
patch('runtime.py','try:\n upload(want)',"""if mode=='promote':
 db=before['bindings']['ASK_JOURNAL']
 dbid=db.get('database_id',db.get('id'))
 def sql(statement):
  result=api('POST','/d1/database/'+dbid+'/query',json.dumps({'sql':statement}).encode(),'application/json')
  assert len(result)==1 and result[0]['success']
  return result[0].get('results',[])
 def columns():return {c['name'] for c in sql('PRAGMA table_info(ask_attempts)')}
 assert {'request_id','stage','receipt_hash'}<=columns()
 for col in ('failure_code','clarification_field'):
  if col not in columns():
   statement=(src/(col.replace('_','-')+'.sql')).read_text().split('-- Add only after PRAGMA table_info(ask_attempts) confirms absence.')[-1].strip()
   assert statement.startswith('ALTER TABLE ask_attempts ADD COLUMN '+col+' TEXT CHECK(') and statement.count(';')==1
   sql(statement)
  assert col in columns()
 print('ASK_DIAGNOSTIC_COLUMNS_VERIFIED')
try:
 upload(want)""")
