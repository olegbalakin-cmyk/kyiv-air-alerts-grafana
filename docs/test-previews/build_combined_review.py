"""Assemble the owner-requested frozen, noindex combined Pages review.
No source collectors, database access, Netlify deployment, or production writes.
Run in a disposable checkout of the exact site-prod revision.
"""
import calendar
import datetime as dt
import json
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

CONTROL, OUTPUT, TOOLS, PROOF = map(lambda s: Path(s).resolve(), sys.argv[1:5])
BASE = "/kyiv-air-alerts-grafana/review-2026-12-04/"
SRC = Path("kyiv-air-alerts-grafana")
PROD = "f3f19f38d82a49a3f884db7964b71007ce11ae5d"
KPI_BASE = "b94ad01427213eb92d5eac627f5ec50f532fde73"
KPI_HEAD = "0834ee26e145b4a3b43f5db015fcb2db1b4fceed"
SEO_BASE = "fb89808286d3d051bcae2ace347f78e177e9eb71"
SEO_HEAD = "730cd7db87ab0cbb02b019160f18ff8fceef80a7"

def run(*args):
    subprocess.run(args, check=True)

def git(*args):
    return subprocess.check_output(["git", *args])

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def copy_reviewed(ref, base, paths):
    for name in paths:
        path = Path(name)
        content = git("show", ref + ":" + name)
        if path.exists() and path.read_bytes() != content:
            previous = git("show", base + ":" + name)
            require(path.read_bytes() == previous, "Unreviewed source drift: " + name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)

def replace_once(text, old, new):
    require(text.count(old) == 1, "Patch anchor: " + old[:140])
    return text.replace(old, new, 1)

def indexed_day(city, day):
    i = (day - dt.date.fromisoformat(city["start"])).days
    require(0 <= i < len(city["counts"]), "Historical day outside index")
    return city["counts"][i], city["daily_started_alert_duration_seconds"][i]

require(git("rev-parse", "HEAD").decode().strip() == PROD, "Unexpected snapshot")
for ref in (KPI_BASE, KPI_HEAD, SEO_BASE, SEO_HEAD):
    run("git", "fetch", "--no-tags", "--depth=1", "origin", ref)
copy_reviewed(KPI_HEAD, KPI_BASE, [
    str(SRC / "pages-preview" / f) for f in ("app.js", "index.html", "kpi-range.js")
] + [str(SRC / "tests/test_city_period_kpi_sync.js"), "tests/kpi_month_tail_snapshot_probe.cjs", "tests/test_kpi_month_tail.cjs"])
copy_reviewed(SEO_HEAD, SEO_BASE, [
    str(SRC / "scripts/build_historical_static_archive.py"), "tests/test_seo_archive_discoverability.py"])
PROOF.mkdir(parents=True, exist_ok=True)
dashboard = json.loads((SRC / "data/dashboard_data.json").read_bytes())
derived = json.loads((SRC / "data/site_derived.json").read_bytes())
old = json.loads(Path("historical-daily-kpi.json").read_bytes())
require(git("hash-object", "historical-daily-kpi.json").decode().strip() == "5a88388445f0bb6c6ed58cb3972ca1b6bc577bc0", "Prototype baseline drift")
require(dashboard["meta"]["publication_authority"]["release_manifest_sha256"] ==
        derived["meta"]["publication_authority"]["release_manifest_sha256"], "Mixed release")
run("node", "--test", "tests/test_kpi_month_tail.cjs")
for f in ("test_kpi_interval_windows.js", "test_all_time_period.js", "test_city_period_kpi_sync.js", "test_historical_max.js", "test_live_history_binding.js"):
    run("node", str(SRC / "tests" / f))
run("node", "tests/kpi_month_tail_snapshot_probe.cjs", str(SRC / "data/dashboard_data.json"),
    str(SRC / "data/site_derived.json"), str(PROOF / "kpi-proof.json"))
index = dashboard["historical_daily_kpi"]
tmp = Path("historical-review-index.json")
run("python3", str(SRC / "scripts/export_verified_neon_historical_kpi.py"),
    "--dashboard", str(SRC / "data/dashboard_data.json"), "--output", str(tmp))
tmp.replace("historical-daily-kpi.json")
run("python3", "-m", "unittest", "discover", "-s", "tests", "-p", "test_seo_*archive*.py", "-v")
prototype = (CONTROL / "docs/test-previews/air-alerts-duration-test.html").read_text()
m = re.search(r"^const data=(\{[^\n]+\});\s*$", prototype, flags=re.M)
require(m is not None, "Prototype data not found")
old_bins = json.loads(m.group(1))
require(set(old_bins) == set(index["cities"]) == set(dashboard["multicity_meta"]["production_city_keys"]), "City membership")
bins, absent = {}, []
for key, records in old_bins.items():
    bins[key] = {}
    new_months = {row["month"]: row for row in derived["explorations"]["cities"][key]["monthly"]}
    for row in records:
        ym = "2026-%02d" % row[0]
        if len(row) != 13:
            absent.append([key, ym, "previously_unreconciled"])
            continue
        a, b = old["cities"][key], index["cities"][key]
        okay = ym in b["verified_metric_months"] and ym in new_months
        if okay:
            for d in range(1, calendar.monthrange(2026, row[0])[1] + 1):
                day = dt.date(2026, row[0], d)
                oc, os = indexed_day(a, day)
                nc, ns = indexed_day(b, day)
                if nc != oc or abs(ns-os) > 0.011:
                    okay = False
                    break
        counts = row[7:]
        if not okay or sum(counts) != new_months[ym]["alerts_started"]:
            absent.append([key, ym, "snapshot_drift"])
            continue
        require(all(type(v) is int and v >= 0 for v in counts), "Invalid episode bins")
        bins[key][ym] = counts
require(all(bins.values()), "A city has no reconciled episode month")
report = {"snapshot": PROD, "source_generation": dashboard["meta"]["generated_at"],
          "release_manifest_sha256": dashboard["meta"]["publication_authority"]["release_manifest_sha256"],
          "cities": len(bins), "verified_episode_months": sum(map(len, bins.values())),
          "missing": absent, "bins": bins}
(PROOF / "duration-proof.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
print("COMBINED_REVIEW_DURATION_PARITY", report["verified_episode_months"], "of 230", flush=True)

# Run the production static build command locally; never invoke a deploy CLI.
command = tomllib.loads(Path("netlify.toml").read_text())["build"]["command"]
run("bash", "-e", "-o", "pipefail", "-c", command)
site = Path("_site")
for f in ("site_derived.json", "active23_source_capture.json", "kyiv_threat_mix.json"):
    shutil.copyfile(SRC / "data" / f, site / f)
shutil.copyfile(TOOLS / "node_modules/chart.js/dist/chart.umd.js", site / "chart.umd.js")
# Freeze data requests to this public Git snapshot; retain authority checks.
app_path = site / "app.js"
app = app_path.read_text()
app = replace_once(app, 'const DATA_URL = RAW_DATA_BASE + "dashboard_data.json";',
    "const PREVIEW_BASE = " + json.dumps(BASE) + ";\nconst PREVIEW_EPISODE_BINS = " +
    json.dumps(bins, separators=(",", ":"), ensure_ascii=False) + ';\nconst DATA_URL = "data.json";')
for const, file in (("DERIVED_DATA_URL", "site_derived.json"),
                    ("ACTIVE23_SOURCE_URL", "active23_source_capture.json"),
                    ("KYIV_THREAT_MIX_URL", "kyiv_threat_mix.json")):
    app = replace_once(app, f'const {const} = RAW_DATA_BASE + "{file}";', f'const {const} = "{file}";')
app = replace_once(app, r'return /^\/en(?:\/|$)/.test(location.pathname)?"en":"uk";',
                   r'return /^\/en(?:\/|$)/.test(location.pathname.slice(PREVIEW_BASE.length-1))?"en":"uk";')
app = replace_once(app, 'const target=next==="en"?"/en/":"/";',
                   'const target=PREVIEW_BASE+(next==="en"?"en/":"");')
app = replace_once(app, "const path=location.pathname;",
                   "const path=location.pathname.slice(PREVIEW_BASE.length-1);")
app = replace_once(app, 'url.pathname=pathname;url.searchParams.delete("lang");',
                   'url.pathname=PREVIEW_BASE+pathname.slice(1);url.searchParams.delete("lang");')
# Add a single mode selector to the existing chart, preserve extremes chart.
start = app.index("  const labels = rows.map(row => row.month);", app.index("function renderAlertBurden("))
end = app.index("  if (state.charts.extremesChart) state.charts.extremesChart.destroy();", start)
app = app[:start] + r'''
  const labels = rows.map(row => row.month);
  const extremesLabels = extremesRows.map(row => row.month);
  const episodes = $("burdenMode")?.value === "alerts";
  const excludeZero = !episodes && Boolean($("heavyDaysExcludeZero")?.checked);
  setLocalizedText('label[for="burdenMode"]',"Розподіл","Distribution");
  setOptionText("burdenMode","days","За добами","By day");
  setOptionText("burdenMode","alerts","За тривогами","By alert");
  $("heavyDaysExcludeZero")?.closest("label")?.classList.toggle("hidden",episodes);
  if ($("heavyDaysExcludeZero")) $("heavyDaysExcludeZero").disabled=episodes;
  setCardCopy("heavyDaysChart",
    episodes?"Розподіл тривог за тривалістю":"Розподіл діб за часом під тривогою",
    episodes?"Distribution of individual alert durations":"Distribution of days by time under alert",
    episodes?"Кожен стовпчик — 100% завершених тривог, що почалися в місяці. Повна тривалість відноситься до місяця початку.":"Кожен стовпчик — 100% календарних діб місяця за фактичним часом під тривогою.",
    episodes?"Each bar shows completed alerts starting in that month, grouped by their full duration.":"Each bar shows calendar days in the month by actual time under alert.");
  setLocalizedText("#alertBurdenSection .section-heading p","Розподіл діб або окремих тривог і динаміка найдовших епізодів.","Distribution of days or individual alerts, plus the longest episodes.");
  const dayKeys = [["zero",tr("Без тривог","No alerts")],["lt1",tr("До 1 год","Under 1 hr")],
    ["h1_3",tr("1–<3 год","1–<3 hr")],["h3_6",tr("3–<6 год","3–<6 hr")],
    ["h6_12",tr("6–<12 год","6–<12 hr")],["h12plus",tr("12+ год","12+ hr")]];
  const alertKeys = [[0,tr("До 15 хв","Under 15 min")],[1,tr("15–<30 хв","15–<30 min")],
    [2,tr("30–<60 хв","30–<60 min")],[3,tr("1–<2 год","1–<2 hr")],
    [4,tr("2–<4 год","2–<4 hr")],[5,tr("4+ год","4+ hr")]];
  const allKeys = episodes ? alertKeys : dayKeys;
  const keys = excludeZero ? allKeys.filter(([k])=>k!=="zero") : allKeys;
  const burdenColors = ["#7f8c99","#62a0ea","#8ff0a4","#f8e45c","#ff9f43","#ef4444"];
  const values = rows.map(row=>episodes ?
    (PREVIEW_EPISODE_BINS[key]?.[row.month] ?? null) :
    dayKeys.map(([bucket])=>Number(row.burden_day_counts?.[bucket]||0)));
  const totals = rows.map((row,i)=>{
    const v=values[i];
    if(v===null)return null;
    return episodes?v.reduce((s,n)=>s+n,0):Math.max(0,Number(row.days_covered||0)-(excludeZero?v[0]:0));
  });
  const verified=values.filter(v=>v!==null).length;
  const note=$("durationCoverageNote");
  note.classList.toggle("hidden",!episodes);
  note.textContent=episodes?tr(
    "Тестовий зріз: січень–жовтень 2026. Підтверджено "+verified+" із "+rows.length+" обраних місяців. Порожні стовпчики — немає перевіреного розподілу або не було тривог.",
    "Test snapshot: January–October 2026. Verified "+verified+" of "+rows.length+" selected months. Empty bars indicate unavailable distributions or zero alerts."):"";
  setLocalizedText("#durationChartNote","У підказці та CSV — частка і абсолютна кількість.","Tooltip and CSV show percentages and absolute counts.");
  if(state.charts.heavyDaysChart)state.charts.heavyDaysChart.destroy();
  state.charts.heavyDaysChart=new Chart($("heavyDaysChart"),{
    type:"bar",data:{labels,datasets:keys.map(([bucket,label])=>{
      const j=allKeys.findIndex(([k])=>k===bucket);
      const counts=values.map(v=>v===null?null:v[j]);
      return {label,data:counts.map((n,i)=>n===null||totals[i]===null?null:totals[i]>0?n/totals[i]*100:0),
        dayCounts:counts,denominatorDays:totals,backgroundColor:burdenColors[j]+"bb",borderWidth:0,stack:"burden"};
    })},options:{responsive:true,maintainAspectRatio:false,animation:false,interaction:{mode:"index",intersect:false},
      plugins:{legend:{labels:{color:TEXT,boxWidth:14,usePointStyle:true}},tooltip:{callbacks:{
        label(ctx){const i=ctx.dataIndex;return ctx.dataset.label+": "+fmt(ctx.parsed.y,1)+"% · "+ctx.dataset.dayCounts[i]+
          tr(" із "," of ")+totals[i]+(episodes?tr(" тривог"," alerts"):tr(" діб"," days"));},
        footer(items){if(!excludeZero||!items.length)return "";return tr("Не враховано діб без тривог: ","Days without alerts excluded: ")+values[items[0].dataIndex][0];}
      }}},scales:{x:{stacked:true,ticks:{color:TEXT,maxRotation:0},grid:{color:GRID}},
        y:{stacked:true,min:0,max:100,ticks:{color:TEXT,callback:v=>v+"%"},grid:{color:GRID},
          title:{display:true,color:TEXT,text:episodes?tr("Частка тривог","Share of alerts"):
          excludeZero?tr("Частка діб із тривогами","Share of alert days"):tr("Частка діб місяця","Share of days in month")}}}}
  });

''' + app[end:]
app = replace_once(app, 'headers.push(' + chr(96) + '$' + '{label} [%]' + chr(96) + ', ' + chr(96) + '$' + '{label} [days]' + chr(96) + ');',
                   'headers.push(label+" [%]",label+($("burdenMode")?.value==="alerts"?" [alerts]":" [days]"));')
app = replace_once(app, 'if (chartId === "heavyDaysChart" && $("heavyDaysExcludeZero")?.checked) parts.push("alert-days-only");',
                   'if(chartId==="heavyDaysChart"){parts.push($("burdenMode")?.value==="alerts"?"by-alert":"by-day");if($("burdenMode")?.value!=="alerts"&&$("heavyDaysExcludeZero")?.checked)parts.push("alert-days-only");}')
app = replace_once(app, 'if ($("heavyDaysExcludeZero")?.checked) params.set("heavyexclude", "1");',
                   'if($("burdenMode")?.value==="alerts")params.set("burdenmode","alerts");else if($("heavyDaysExcludeZero")?.checked)params.set("heavyexclude","1");')
app = replace_once(app, '  $("burdenYear")?.addEventListener("change", () => { renderAlertBurden($("citySelect").value); updateUrl(); });',
                   '  $("burdenMode")?.addEventListener("change",()=>{renderAlertBurden($("citySelect").value);updateUrl();});\n  $("burdenYear")?.addEventListener("change", () => { renderAlertBurden($("citySelect").value); updateUrl(); });')
app = replace_once(app, '  if ($("burdenYear")) $("burdenYear").dataset.requested = getParams().get("burdenyear") || "";',
                   '  if($("burdenMode"))$("burdenMode").value=getParams().get("burdenmode")==="alerts"?"alerts":"days";\n  if ($("burdenYear")) $("burdenYear").dataset.requested = getParams().get("burdenyear") || "";')
app_path.write_text(app)
run("node", "--check", str(app_path))
for htmlpath in site.rglob("*.html"):
    html = htmlpath.read_text()
    html = re.sub(r'<meta name="robots"[^>]*>', '<meta name="robots" content="noindex,nofollow">', html)
    if 'name="robots"' not in html:
        html = html.replace("<head>", '<head><meta name="robots" content="noindex,nofollow">', 1)
    # Rebase navigation and assets; preserve production canonical URLs for review.
    html = re.sub(r'(href|src)="(/(?!/)[^"]*)"', lambda m:m.group(1)+'="'+BASE+m.group(2).lstrip("/")+'"', html)
    if htmlpath in (site / "index.html", site / "en/index.html"):
        if "<base href=" not in html:
            html = replace_once(html, "<head>", '<head>\n<base href="'+BASE+'">')
        lang = "en" if htmlpath.parent.name=="en" else "uk"
        text = ("REVIEW ONLY · frozen 4 December 2026 data" if lang=="en" else "ТЕСТОВА ВЕРСІЯ · знімок даних за 4 грудня 2026 року")
        html = re.sub(r'(<body\b[^>]*>)', lambda m:m.group(1)+'<div style="background:#263a4d;color:#eef6ff;text-align:center;padding:8px;font:600 14px system-ui">'+text+'</div>',html,count=1)
        html = replace_once(html, '<div class="control insight-year-control">\n              <label for="burdenYear">',
            '<div class="control insight-year-control"><label for="burdenMode">Розподіл</label><select id="burdenMode"><option value="days">За добами</option><option value="alerts">За тривогами</option></select></div>\n            <div class="control insight-year-control">\n              <label for="burdenYear">')
        html = replace_once(html, '<div class="chart-wrap insight-chart"><canvas id="heavyDaysChart"></canvas></div>',
            '<div class="chart-wrap insight-chart"><canvas id="heavyDaysChart"></canvas></div><p id="durationCoverageNote" class="chart-subtitle insight-note hidden" role="status"></p>')
        html = replace_once(html, '<p class="chart-subtitle insight-note">У підказці показано і відсоток, і абсолютне число днів.</p>',
            '<p class="chart-subtitle insight-note" id="durationChartNote">У підказці та CSV — частка і абсолютна кількість.</p>')
        html = replace_once(html, "https://cdn.jsdelivr.net/npm/chart.js@4.4.7/dist/chart.umd.min.js", "chart.umd.js")
    htmlpath.write_text(html)
require(not OUTPUT.exists(), "Unexpected existing review output")
shutil.copytree(site, OUTPUT)
print("COMBINED_REVIEW_BUILD_PASS", flush=True)
