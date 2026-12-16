import os,sys,re,shutil,json,hashlib
from pathlib import Path
src=Path(__file__).parent
prior,pages,out=map(Path,sys.argv[1:])
root=pages/'review-ask-2026-12-14'
out.mkdir(exist_ok=True)
new=out/'worker'
shutil.copytree(prior/'worker',new)
def change(p,a,b):
 s=p.read_text();assert s.count(a)==1,(p,a[:50],s.count(a));p.write_text(s.replace(a,b))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def inv():return {str(f.relative_to(pages)):sha(f) for f in pages.rglob('*') if f.is_file()}
before=inv()
for p in (prior/'frontend').rglob('*'):
 if p.is_file():assert sha(p)==sha(root/p.relative_to(prior/'frontend'))
core=new/'core.mjs';cal=new/'calendar.mjs';parser=new/'interpreter.mjs'
core.write_text(core.read_text()+'\n'+(src/'records.mjs').read_text())
cal.write_text(cal.read_text()+'\n'+(src/'intent.mjs').read_text())
change(core,'export function validatePlan(p){','export function validatePlan(p){if(p?.op==="record")return validateRecord(p);')
change(core,'validatePlan(p);if(p.op==="clarify")','validatePlan(p);if(p.op==="record")return calendarRecord(idx,p);if(p.op==="clarify")')
change(core,'if(r.op==="clarify")','if(r.op==="record")return recordText(r,uk,includeSource);if(r.op==="clarify")')
change(parser,'guardWeekdayRange,guardClarification}', 'guardWeekdayRange,guardClarification,recordIntent}')
change(parser,' const raw=output?',""" const record=recordIntent(question,asOf);
 if(record)return validatePlan(record);
 const raw=output?""")
version='20261216-records1'
client=root/'ask-inline.mjs'
client.write_text(client.read_text().replace('20261215-clarification1',version))
shutil.copyfile(core,root/'ask-inline-core.mjs')
(root/'ask-inline-calendar.mjs').write_text(cal.read_text().replace("from './core.mjs'",f"from './ask-inline-core.mjs?v={version}'"))
app=root/'app.js'
descs=['Статистика повітряних тривог у 23 містах України. Порівнюйте кількість і тривалість тривог за днями, тижнями, місяцями та роками.', 'Explore air alert statistics for 23 Ukrainian cities. Compare alert counts and time under alert by day, week, month and year.']
old=re.findall(r'const md=tr\("([^"]+)","([^"]+)"\)',app.read_text());assert len(old)==1
for a,b in zip(old[0],descs):change(app,a,b)
change(app,'if(brandLogo)brandLogo.src=', 'if(brandLogo)brandLogo.alt=tr("Повітряні тривоги","Air alerts");if(brandLogo)brandLogo.src=')
change(app,'setLocalizedText(".header-copy h1","Повітряні тривоги","Air alerts");','')
base='https://ukraine-air-alerts.netlify.app/'
for i,page in enumerate([root/'index.html',root/'en/index.html']):
 lang=['uk','en'][i];url=base+('en/' if i else '')
 s=page.read_text().replace('20261215-clarification1',version).replace('app.js?v=20261215-ask-live1','app.js?v='+version)
 assert 'noindex,nofollow' in s and len(descs[i])<=155
 for tag in ['name="description"','property="og:description"','name="twitter:description"']:
  s,n=re.subn('(<meta '+tag+' content=")[^"]*"',lambda m:m[1]+descs[i]+'"',s);assert n==1
 name=['Повітряні тривоги','Air alerts'][i]
 s,n=re.subn(r'(<img id="headerBrandLogo" [^>]+) alt=""([^>]+) aria-hidden="true">\s*<h1 [^>]+>[^<]+</h1>',lambda m:'<h1 style="margin:0">'+m[1]+' alt="'+name+'"'+m[2]+'></h1>',s);assert n==1
 web={'@type':'WebSite','@id':base+'#website','url':base,'name':'Повітряні тривоги','alternateName':'Air alerts','inLanguage':['uk','en']}
 data={'@type':'Dataset','@id':base+'#alerts','url':url,'isPartOf':{'@id':web['@id']},'name':re.search('property="og:title" content="([^"]+)',s)[1],'description':descs[i],'inLanguage':lang,'spatialCoverage':{'@type':'Country','name':['Україна','Ukraine'][i]},'variableMeasured':[['Кількість початків тривог','Час під тривогою'],['Alert starts','Time under alert']][i]}
 schema=json.dumps({'@context':'https://schema.org','@graph':[web,data]},ensure_ascii=False)
 s=s.replace('</head>','<script type="application/ld+json">'+schema+'</script>\n</head>')
 assert 'charset="utf-8"' in s and version in s and '�' not in s
 page.write_text(s)
after=inv();diff=sorted(k for k in after if after[k]!=before[k])
assert set(before)==set(after) and set(diff)=={'review-ask-2026-12-14/'+f for f in ['index.html','en/index.html','app.js','ask-inline.mjs','ask-inline-core.mjs','ask-inline-calendar.mjs']}
(out/'changed.txt').write_text(''.join(after[k]+'  '+k+'\n' for k in diff))
print('PREVIEW_ONLY',len(diff),len(after)-len(diff))
