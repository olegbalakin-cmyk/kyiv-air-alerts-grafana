#!/usr/bin/env python3
"""Read-only browser gate on the exact built bundle and same-checkout data."""
import functools
import http.server
import json
from pathlib import Path
import shutil
import threading
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

root = Path("_site").resolve()
data = Path("kyiv-air-alerts-grafana/data").resolve()
dashboard = json.loads((data / "dashboard_data.json").read_text())
cities = dashboard["multicity_meta"]["production_city_keys"]
assert len(cities) == 23
index = json.loads((root / "historical-daily-kpi.json").read_text())
assert index["meta"]["verified_count"] == 23
assert index["meta"]["release_manifest_sha256"] == dashboard["meta"]["publication_authority"]["release_manifest_sha256"]
out = Path("/tmp/combined-browser-proof")
out.mkdir(parents=True, exist_ok=True)
report = {"scope": "exact local static bundle and same-checkout Git data", "cities": len(cities), "cases": [], "js_errors": [], "missing_assets": []}
server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(root)))
threading.Thread(target=server.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{server.server_port}/"
raw = "/olegbalakin-cmyk/kyiv-air-alerts-grafana/site-prod/kyiv-air-alerts-grafana/data/"
try:
    with sync_playwright() as pw:
        binary = shutil.which("google-chrome") or shutil.which("chromium")
        assert binary, "CHROMIUM_NOT_INSTALLED"
        browser = pw.chromium.launch(executable_path=binary, headless=True, args=["--no-sandbox"])
        report["browser"] = browser.version
        for lang, path, viewport in (("uk", "", {"width": 1440, "height": 1050}), ("en", "en/", {"width": 390, "height": 844})):
            ctx = browser.new_context(viewport=viewport, timezone_id="Europe/Kyiv")
            ctx.add_init_script("localStorage.setItem('air-alerts-intro-tour-v6','1')")
            def route(r):
                u = urlparse(r.request.url)
                if r.request.url.startswith(base):
                    r.continue_()
                elif u.netloc == "raw.githubusercontent.com" and u.path.startswith(raw):
                    target = (data / u.path[len(raw):]).resolve()
                    assert target.is_relative_to(data) and target.is_file(), u.path
                    r.fulfill(path=target, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"})
                elif u.netloc == "cdn.jsdelivr.net" and u.path == "/npm/chart.js@4.4.7/dist/chart.umd.min.js":
                    r.continue_()
                else:
                    r.abort()
            ctx.route("**/*", route)
            page = ctx.new_page()
            page.on("pageerror", lambda e: report["js_errors"].append(str(e)))
            page.on("response", lambda r: report["missing_assets"].append(r.url) if r.url.startswith(base) and r.status >= 400 else None)
            page.goto(base + path, wait_until="domcontentloaded")
            page.wait_for_function("typeof state !== 'undefined' && !!state.data && !!state.charts.cityIntensityChart", timeout=90000)
            assert page.locator("html").get_attribute("lang") == lang
            for city in cities:
                page.locator("#citySelect").select_option(city)
                for period in ("daily28", "monthly", "allTime"):
                    page.locator("#cityPeriod").select_option(period)
                    result = page.evaluate("""() => ({city:document.querySelector('#citySelect').value,period:document.querySelector('#cityPeriod').value,complete:state.lastCityKpi?.complete, kpi:document.querySelector('#kpiAlerts').textContent, hours:document.querySelector('#kpiHours').textContent, labels:state.charts.cityIntensityChart?.data.labels.length, width:state.charts.cityIntensityChart?.width, duration:state.charts.cityDurationChart?.data.labels.length})""")
                    assert result["city"] == city and result["period"] == period and result["complete"] is True, (lang, city, period, result)
                    assert result["kpi"].strip() not in ("", "—") and result["hours"].strip() not in ("", "—"), (lang, city, period, result)
                    assert result["labels"] and result["width"] and result["duration"] == result["labels"], (lang, city, period, result)
                    report["cases"].append({"lang":lang, **result})
            page.locator("#citySelect").select_option("kyiv")
            page.screenshot(path=str(out / f"{lang}-dashboard.png"))
            page.goto(base + path + "stats/kyiv/2026-11/")
            assert page.locator("html").get_attribute("lang") == lang
            count = page.locator(".summary strong[data-month-count]")
            seconds = page.locator(".summary strong[data-month-seconds]")
            assert count.count() == seconds.count() == 1
            assert count.is_visible() and seconds.is_visible()
            month = next(m for m in dashboard["cities"]["kyiv"]["monthly"] if m["month"] == "2026-11")
            assert month.get("is_partial_period") is not True
            assert int(count.get_attribute("data-month-count")) == month["alerts_started"]
            assert abs(float(seconds.get_attribute("data-month-seconds")) - month["total_alert_duration_seconds"]) <= 0.01
            page.screenshot(path=str(out / f"{lang}-november.png"))
            ctx.close()
        browser.close()
    assert len(report["cases"]) == 138
    assert not report["js_errors"] and not report["missing_assets"], report
    report["verdict"] = "PASS"
finally:
    server.shutdown()
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
