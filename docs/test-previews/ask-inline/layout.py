"""Move the tested inline Ask Data panel after KPIs and extend the existing tour.
No data, calculation, model, or production changes."""
from pathlib import Path
import re,sys
def once(s,a,b):
    assert s.count(a)==1,("missing/duplicate",a[:100])
    return s.replace(a,b,1)
def patch_site(site):
    site=Path(site)
    for rel in ("index.html","en/index.html"):
        f=site/rel
        h=f.read_text(encoding="utf-8")
        matches=list(re.finditer(r'<section id="askInline" class="panel" aria-labelledby="askInlineTitle">[\s\S]*?</section>',h))
        assert len(matches)==1,rel
        panel=matches[0].group(0)
        h=once(h,panel,"")
        note='<p id="kpiRangeNote" class="kpi-range-note" aria-live="polite"></p>'
        h=once(h,note,note+"\n\n    "+panel)
        assert h.index('class="panel controls-panel"')<h.index('class="kpi-grid"')<h.index('id="kpiRangeNote"')<h.index('id="askInline"')<h.index('class="chart-grid"')
        h=once(h,'src="app.js?v=20261130-month-tail1"','src="app.js?v=20261214-ask-inline-tour1"')
        f.write_text(h,encoding="utf-8")
    app=site/"app.js"
    s=app.read_text(encoding="utf-8")
    assert s.count('const TOUR_STORAGE_KEY = "air-alerts-intro-tour-v6";')==1
    marker='  {\n    selector:"#cityIntensityChart",\n    closest:".chart-card",'
    step='''  {
    selector:"#askInline",
    titleUk:"Запитати дані",
    titleEn:"Ask the data",
    textUk:"Поставте запитання про історію тривог у 23 містах або натисніть на один із прикладів. Відповідь з’явиться тут, не змінюючи обране місто, період чи графіки. У тестовій версії працюють перевірені приклади; довільні запитання стануть доступні після підключення ШІ.",
    textEn:"Ask about historical air raid alerts in 23 cities or click an example. The answer appears here without changing the selected city, period or charts. Verified examples work in this preview; free-text questions will be available when AI is connected."
  },
'''
    assert 'selector:"#askInline"' not in s
    s=once(s,marker,step+marker)
    app.write_text(s,encoding="utf-8")
    print("ASK_INLINE_LAYOUT_TOUR_PATCH_PASS")
if __name__=="__main__":
    patch_site(sys.argv[1])
