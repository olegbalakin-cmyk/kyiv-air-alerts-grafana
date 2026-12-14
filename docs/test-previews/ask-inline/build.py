"""Assemble the actual dashboard with one additive compact panel. Frozen/noindex test only."""
import json,re,shutil,subprocess,sys,tomllib
from pathlib import Path
from html import escape
src,assets,tools,proof,out=map(lambda s:Path(s).resolve(),sys.argv[1:6])
BASE="/kyiv-air-alerts-grafana/review-ask-2026-12-14/"
PIN="32db3eacac791c0dff3ad53170b613552e45dda3"
def run(*a,**kw):subprocess.run(a,check=True,**kw)
def once(s,a,b):
 assert s.count(a)==1,("missing/duplicate anchor",a[:120])
 return s.replace(a,b,1)
def git(*a):return subprocess.check_output(["git","-C",str(src),*a],text=True).strip()
assert git("rev-parse","HEAD")==PIN
p=src/"kyiv-air-alerts-grafana"
for name,sha in {"dashboard_data.json":"e6728f43d523530a27dfd4785d4a5fc4cec4e6f3","site_derived.json":"848729d07b5202922d72e9697df85cd30778a633","active23_source_capture.json":"72a6b8c7a6b7e8b56b7a4b0d90668fdfb3ce766b","kyiv_threat_mix.json":"8e168386e817e03edd1e24cf813cde069f7f0f43"}.items():
 assert git("hash-object",str(p/"data"/name))==sha,name
for name,sha in {"index.html":"f162e6cd1af99e982e59f5821cdeafb936eb3d8c","styles.css":"f334c5c7ac71a35536b80d5dca93e8015f45a1f7","app.js":"27d2373bf224d3165f82340728c9dab997ad5f1a"}.items():assert git("hash-object",str(p/"pages-preview"/name))==sha,name
command=tomllib.loads((src/"netlify.toml").read_text())["build"]["command"]
run("bash","-e","-o","pipefail","-c",command,cwd=src)
site=src/"_site"
for name in ("site_derived.json","active23_source_capture.json","kyiv_threat_mix.json"):shutil.copyfile(p/"data"/name,site/name)
shutil.copyfile(tools/"node_modules/chart.js/dist/chart.umd.js",site/"chart.umd.js")
app=(site/"app.js").read_text()
app=once(app,'const DATA_URL = RAW_DATA_BASE + "dashboard_data.json";','const ASK_PREVIEW_BASE = '+json.dumps(BASE)+';\nconst DATA_URL = "data.json";')
for name,file in (("DERIVED_DATA_URL","site_derived.json"),("ACTIVE23_SOURCE_URL","active23_source_capture.json"),("KYIV_THREAT_MIX_URL","kyiv_threat_mix.json")):
 app=once(app,'const '+name+' = RAW_DATA_BASE + "'+file+'";','const '+name+' = "'+file+'";')
app=once(app,r'return /^\/en(?:\/|$)/.test(location.pathname)?"en":"uk";',r'return /^\/en(?:\/|$)/.test(location.pathname.slice(ASK_PREVIEW_BASE.length-1))?"en":"uk";')
app=once(app,'const target=next==="en"?"/en/":"/";','const target=ASK_PREVIEW_BASE+(next==="en"?"en/":"");')
app=once(app,"const path=location.pathname;","const path=location.pathname.slice(ASK_PREVIEW_BASE.length-1);")
app=once(app,'url.pathname=pathname;url.searchParams.delete("lang");','url.pathname=ASK_PREVIEW_BASE+pathname.slice(1);url.searchParams.delete("lang");')
(site/"app.js").write_text(app)
run("node","--check",str(site/"app.js"))
for file in ("ask-inline.css","ask-inline.mjs","ask-inline-core.mjs"):shutil.copyfile(assets/file,site/file)
shutil.copyfile(assets/"fixture.mjs",site/"fixture-build.mjs")
run("node",str(site/"fixture-build.mjs"),str(p/"data/dashboard_data.json"),str(proof),str(site/"ask-inline-fixture.json"))
(site/"fixture-build.mjs").unlink()
bundle=json.loads((site/"ask-inline-fixture.json").read_text())
def panel(uk):
 t=({"heading":"Запитати дані","intro":"Поставте запитання про статистику повітряних тривог у 23 містах. Відповідь розраховується за історичними даними.","ph":"Ваше запитання про тривоги…","submit":"Запитати","examples":"Наприклад:","test":"Тестова версія · перевірені приклади · без підключення ШІ","answer":"Відповідь","copy":"Скопіювати","method":"Як сформовано відповідь","details":"ШІ розпізнаватиме місто, період та показник. Розрахунок виконується за історичними даними: лише завершені доби. Це не сервіс оперативних сповіщень. Не вводьте персональні дані."} if uk else {"heading":"Ask the data","intro":"Ask about air raid alert statistics in 23 cities. Answers are calculated from historical data.","ph":"Your question about alerts…","submit":"Ask","examples":"For example:","test":"Preview · verified examples · AI not connected","answer":"Answer","copy":"Copy","method":"How the answer was calculated","details":"AI will identify the city, dates and metric. Calculations use historical data for completed calendar days only. This is not a real-time alert service. Do not enter personal information."})
 ids=[1,9] if uk else [3,11]
 ex=''.join('<button class="ask-example" type="button">'+escape(next(x["question"] for x in bundle["examples"] if x["id"]==i))+'</button>' for i in ids)
 return f'''<section id="askInline" class="panel" aria-labelledby="askInlineTitle">
<h2 id="askInlineTitle">{t["heading"]}</h2><p class="ask-inline-intro">{t["intro"]}</p>
<form id="askInlineForm"><label for="askInlineQuestion" class="visually-hidden">{t["ph"]}</label><input id="askInlineQuestion" type="text" required minlength="3" maxlength="500" autocomplete="off" placeholder="{t["ph"]}"><button type="submit" class="tour-primary" id="askInlineSubmit">{t["submit"]}</button></form>
<div class="ask-inline-examples"><span>{t["examples"]}</span>{ex}</div><p class="ask-inline-preview">{t["test"]}</p><p id="askInlineStatus" class="ask-inline-status" role="status" aria-live="polite"></p>
<div id="askInlineResult" class="ask-inline-result" hidden><div class="ask-inline-result-head"><h3>{t["answer"]}</h3><button type="button" class="ghost-button" id="askInlineCopy" disabled>{t["copy"]}</button></div><p id="askInlineAnswer" class="ask-inline-text" role="status" aria-live="polite" aria-atomic="true"></p><p id="askInlineSource" class="source-note"></p><details><summary>{t["method"]}</summary><p>{t["details"]}</p></details></div>
</section>'''
for f in site.rglob("*.html"):
 h=f.read_text()
 h=re.sub(r'<meta name="robots"[^>]*>','<meta name="robots" content="noindex,nofollow">',h)
 if 'name="robots"' not in h:h=h.replace("<head>",'<head><meta name="robots" content="noindex,nofollow">',1)
 h=re.sub(r'(href|src)="(/(?!/)[^"]*)"',lambda m:m.group(1)+'="'+BASE+m.group(2).lstrip("/")+'"',h)
 if f in (site/"index.html",site/"en/index.html"):
  uk=f==site/"index.html"
  if "<base href=" not in h:h=once(h,"<head>",'<head>\n<base href="'+BASE+'">')
  assert '<base href="'+BASE+'">' in h
  h=once(h,'<div id="freshnessBanner" class="banner hidden"></div>','<div id="freshnessBanner" class="banner hidden"></div>\n'+panel(uk))
  h=once(h,"</head>",'<link rel="stylesheet" href="ask-inline.css">\n</head>')
  h=once(h,"</body>",'<script type="module" src="ask-inline.mjs"></script>\n</body>')
  h=once(h,"https://cdn.jsdelivr.net/npm/chart.js@4.4.7/dist/chart.umd.min.js","chart.umd.js")
  label="ТЕСТОВА ВЕРСІЯ · дані станом на 14 грудня 2026 року" if uk else "PREVIEW · data as of 14 December 2026"
  h=once(h,"<body>",'<body><div style="background:#263a4d;color:#eef6ff;text-align:center;padding:6px;font:600 12px system-ui">'+label+'</div>')
 f.write_text(h)
assert not out.exists()
shutil.copytree(site,out)
print("ASK_INLINE_BUILD_PASS")
