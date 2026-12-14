"""Transform the exact tested below-KPI Pages snapshot into protected live-question UI.
The preview banner remains because the chart/data snapshot is frozen. No production publishing."""
import json,re,shutil,sys
from pathlib import Path
from release_gate import check_release
site,config=map(Path,sys.argv[1:3])
assets=Path(__file__).parent
cfg=json.loads(config.read_text())
assert cfg["mode"]=="live"
def once(s,a,b):
 assert s.count(a)==1,("missing/duplicate",a[:100])
 return s.replace(a,b,1)
for rel,uk in [("index.html",True),("en/index.html",False)]:
 f=site/rel;h=f.read_text()
 old="Тестова версія · перевірені приклади · без підключення ШІ" if uk else "Preview · verified examples · AI not connected"
 privacy="ШІ розпізнає запит, показники розраховуються за даними сайту. Не вводьте персональні дані." if uk else "AI interprets your question; figures are calculated from site data. Do not enter personal information."
 h=once(h,'<p class="ask-inline-preview">'+old+'</p>','<p class="ask-inline-privacy" id="askInlinePrivacy">'+privacy+'</p>')
 h=once(h,'</form>\n<div class="ask-inline-examples">','</form>\n<div id="askInlineChallenge" hidden></div>\n<div class="ask-inline-examples">')
 h=once(h,'id="askInlineQuestion" type="text"','id="askInlineQuestion" aria-describedby="askInlinePrivacy" type="text"')
 h=once(h,"ШІ розпізнаватиме місто, період та показник." if uk else "AI will identify the city, dates and metric.","ШІ визначає місто, період та показник." if uk else "AI identifies the city, dates and metric.")
 h=once(h,'src="ask-inline.mjs"','src="ask-inline.mjs?v=20261215-live1"')
 h=once(h,'href="ask-inline.css"','href="ask-inline.css?v=20261215-live1"')
 h=once(h,'src="app.js?v=20261214-ask-inline-tour1"','src="app.js?v=20261215-ask-live1"')
 f.write_text(h)
app=site/"app.js";s=app.read_text()
s=once(s,"У тестовій версії працюють перевірені приклади; довільні запитання стануть доступні після підключення ШІ.","ШІ розпізнає запит, а розрахунок виконується за даними сайту. Відповіді враховують лише завершені доби.")
s=once(s,"Verified examples work in this preview; free-text questions will be available when AI is connected.","AI interprets the question and calculations use the site data. Answers cover completed calendar days only.")
app.write_text(s)
css=site/"ask-inline.css";s=css.read_text().replace(".ask-inline-preview",".ask-inline-privacy")
s+="\n#askInlineChallenge:not([hidden]){margin-top:8px;max-width:100%}#askInlineChallenge:empty{margin-top:0}#askInline .ask-example:disabled{opacity:.55;cursor:not-allowed}\n"
css.write_text(s)
shutil.copyfile(assets/"client.mjs",site/"ask-inline.mjs")
assert (site/"ask-inline-fixture.json").is_file()
(site/"ask-inline-fixture.json").unlink()
(site/"ask-inline-config.json").write_text(json.dumps(cfg)+"\n")
check_release(site)
print("ASK_LIVE_UI_PATCH_PASS")
