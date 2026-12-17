#!/usr/bin/env python3
"""Read-only Chromium check on pinned same-generation Git data, no deployments."""
import functools
import http.server
import json
import os
import shutil
import threading
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

root = Path("kyiv-air-alerts-grafana/pages-preview").resolve()
data = root.parent / "data"
dash = json.loads((data / "dashboard_data.json").read_text())
out = Path("/tmp/daily-forecast-tooltip-proof")
out.mkdir(parents=True, exist_ok=True)
original = Path(os.environ["BASELINE_APP"]).resolve()
chart_js = Path(os.environ["CHART_JS"]).resolve()
html_root = Path(os.environ["PREVIEW_HTML"]).resolve()
report = {"source_generated_at": dash["meta"]["generated_at"], "cases": [], "errors": []}
server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(root)))
threading.Thread(target=server.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{server.server_port}/"
def probe(browser, lang, baseline):
    ctx = browser.new_context(viewport={"width": 1440 if lang == "uk" else 390, "height": 1000}, timezone_id="Europe/Kyiv")
    def route(r):
        u = urlparse(r.request.url)
        if r.request.url.startswith(base):
            if u.path in ("/", "/en/"):
                r.fulfill(path=html_root / ("en/index.html" if u.path == "/en/" else "index.html"), content_type="text/html; charset=utf-8")
            elif baseline and u.path == "/app.js":
                r.fulfill(path=original, content_type="application/javascript")
            else:
                r.continue_()
        elif u.hostname == "raw.githubusercontent.com" and "/site-prod/kyiv-air-alerts-grafana/data/" in u.path:
            target = data / Path(u.path).name
            if target.is_file():
                r.fulfill(path=target, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"})
            else:
                r.abort()
        elif u.hostname == "cdn.jsdelivr.net" and u.path == "/npm/chart.js@4.4.7/dist/chart.umd.min.js":
            r.fulfill(path=chart_js, content_type="application/javascript")
        else:
            r.abort()
    ctx.route("**/*", route)
    ctx.add_init_script("localStorage.setItem('air-alerts-intro-tour-v6','1')")
    page = ctx.new_page()
    page.on("pageerror", lambda e: report["errors"].append(str(e)))
    page.clock.set_fixed_time(dash["meta"]["generated_at"])
    page.goto(base + ("en/" if lang == "en" else ""), wait_until="domcontentloaded")
    page.wait_for_function("typeof state !== 'undefined' && !!state.charts.cityIntensityChart", timeout=90000)
    assert page.locator("html").get_attribute("lang") == lang
    results = {}
    for city in ("kyiv", "kharkiv"):
        page.locator("#citySelect").select_option(city)
        for period in ("daily28", "calendarWeekly", "monthly", "quarterly"):
            page.locator("#cityPeriod").select_option(period)
            eligible = page.locator("#showTrend").is_enabled()
            for trend in (False, True) if eligible else (False,):
                page.evaluate("(trend) => {document.querySelector('#showTrend').checked=trend;renderCity();}", trend)
                result = page.evaluate("""() => {
                  const c=state.charts.cityIntensityChart,i=c.data.labels.length-1;
                  const active=c.data.datasets.map((d,j)=>({datasetIndex:j,index:i}))
                    .filter(({datasetIndex})=>Number.isFinite(c.data.datasets[datasetIndex].data[i]));
                  c.tooltip.setActiveElements(active,{x:c.chartArea.right-20,y:c.chartArea.top+20});
                  c.draw();
                  return {overlay:!!c.$active23Overlay, labels:c.data.datasets.map(d=>d.label),
                    raw:c.data.datasets.map(d=>d.data.slice()), dates:c.data.labels,
                    axis:c.options.scales.yAlerts.title.text, trend:c.data.datasets.some(d=>d._isCompletion),
                    tooltip:c.tooltip.body?.map(x=>x.lines).flat() || []};
                }""")
                assert result["tooltip"], (lang, city, period, trend)
                assert result["trend"] == trend
                results[(city, period, trend)] = result
                if not baseline and period == "daily28" and trend:
                    page.locator("#cityIntensityChart").screenshot(path=str(out / f"{lang}-{city}.png"))
    ctx.close()
    return results

try:
    with sync_playwright() as pw:
        binary = shutil.which("google-chrome") or shutil.which("chromium")
        browser = pw.chromium.launch(executable_path=binary, headless=True, args=["--no-sandbox"])
        report["browser"] = browser.version
        for lang in ("uk", "en"):
            old, new = probe(browser, lang, True), probe(browser, lang, False)
            assert old.keys() == new.keys()
            seen_open = set()
            checked_periods = set()
            for (city, period, trend), current in new.items():
                previous = old[(city, period, trend)]
                for key in ("raw", "dates", "overlay", "trend"):
                    assert current[key] == previous[key], (lang, city, period, trend, key)
                if period != "daily28":
                    for key in ("labels", "axis", "tooltip"):
                        assert current[key] == previous[key], (lang, city, period, trend, key)
                else:
                    uk = lang == "uk"
                    fact = current["raw"][1][-1]
                    assert f"{'Тривог' if uk else 'Alerts'}: {fact:.0f}" in current["tooltip"]
                    assert current["axis"] == ("Тривог" if uk else "Alerts")
                    if trend:
                        seen_open.add(current["overlay"])
                        prefix = "Прогноз до кінця доби: " if uk else "Forecast by end of day: "
                        forecast = next(x for x in current["tooltip"] if x.startswith(prefix))
                        count = int(current["raw"][2][-1] + .5)
                        uk_noun = "тривог" if 11 <= count % 100 <= 14 else "тривога" if count % 10 == 1 else "тривоги" if 2 <= count % 10 <= 4 else "тривог"
                        assert forecast == prefix + str(count) + " " + (uk_noun if uk else "alert" if count == 1 else "alerts")
                        hours_prefix = "Прогноз загальної тривалості за добу: " if uk else "Forecast total duration for the day: "
                        assert any(x.startswith(hours_prefix) for x in current["tooltip"])
                if trend:
                    checked_periods.add(period)
                report["cases"].append({"lang":lang,"city":city,"period":period,"trend":trend,"overlay":current["overlay"],"tooltip":current["tooltip"]})
            assert seen_open == {False, True}, (lang, seen_open)
            assert {"daily28","calendarWeekly","monthly"} <= checked_periods, (lang, checked_periods)
        browser.close()
    assert not report["errors"], report["errors"]
    report["verdict"] = "PASS"
    print("BROWSER_PASS", len(report["cases"]), "chart cases; raw series and non-daily tooltip exact parity")
finally:
    server.shutdown()
    (out / "report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
