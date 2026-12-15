"""Actual pointer QA of the tutorial with a bottom-corner host overlay."""
import functools,http.server,json,shutil,sys,threading
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path("_site").resolve();data=Path("kyiv-air-alerts-grafana/data").resolve()
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
server=http.server.ThreadingHTTPServer(("127.0.0.1",0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
base=f"http://127.0.0.1:{server.server_port}/"
raw="/olegbalakin-cmyk/kyiv-air-alerts-grafana/site-prod/kyiv-air-alerts-grafana/data/"
report=[]
def overlay(page):
 page.evaluate("""() => {let f=document.createElement('iframe');f.id='nl-badge-frame';f.title='QA host HUD obstruction';f.style.cssText='position:fixed;bottom:0;right:0;width:180px;height:76px;border:0;z-index:2147483647;pointer-events:auto';document.body.append(f)}""")
def assert_clickable(page,selector):
 x=page.locator(selector);x.click(trial=True,timeout=3500)
def exercise(page,lang):
 page.locator("#showTour").click();page.locator("#introTour").wait_for(state="visible")
 assert_clickable(page,"#tourNext");page.locator("#tourNext").click()
 page.locator("#askInline.tour-target").wait_for(state="visible")
 assert page.locator("#tourTitle").inner_text()==("Запитати дані" if lang=="uk" else "Ask the data")
 assert_clickable(page,"#tourPrev");page.locator("#tourPrev").click()
 page.locator(".controls-panel.tour-target").wait_for(state="visible")
 steps=0
 while page.locator("#introTour").is_visible():
  assert_clickable(page,"#tourNext");page.locator("#tourNext").click();steps+=1
  assert steps<=20
 assert steps>=2
 page.locator("#showTour").click();assert_clickable(page,"#tourSkip");page.locator("#tourSkip").click()
 assert not page.locator("#introTour").is_visible()
 page.locator("#showTour").click();assert_clickable(page,"#tourClose");page.locator("#tourClose").click()
 assert not page.locator("#introTour").is_visible()
 return steps
try:
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=shutil.which("google-chrome") or shutil.which("chromium"),headless=True,args=["--no-sandbox"])
  for lang,path in (("uk",""),("en","en/")):
   for width,height in ((1440,1000),(390,844),(390,520)):
    ctx=browser.new_context(viewport={"width":width,"height":height},timezone_id="Europe/Kyiv",reduced_motion="reduce")
    ctx.add_init_script("localStorage.setItem('air-alerts-intro-tour-v6','1')")
    def route(r):
     u=urlparse(r.request.url)
     if r.request.url.startswith(base):r.continue_()
     elif u.netloc=="raw.githubusercontent.com" and u.path.startswith(raw):
      file=(data/u.path[len(raw):]).resolve();assert file.is_relative_to(data) and file.is_file()
      r.fulfill(path=file,content_type="application/json",headers={"Access-Control-Allow-Origin":"*"})
     elif u.netloc=="cdn.jsdelivr.net" and u.path=="/npm/chart.js@4.4.7/dist/chart.umd.min.js":r.continue_()
     else:r.abort()
    ctx.route("**/*",route)
    p=ctx.new_page();errors=[];p.on("pageerror",lambda e: errors.append(str(e)))
    p.goto(base+path,wait_until="domcontentloaded")
    p.wait_for_function("document.querySelector('#citySelect')?.options.length===23 && !!window.Chart?.getChart(document.getElementById('cityIntensityChart'))",timeout=90000)
    overlay(p);n=exercise(p,lang);assert not errors,errors
    report.append({"language":lang,"viewport":[width,height],"steps":n,"status":"PASS","overlay":"synthetic bottom 76px high host HUD"})
    p.locator("#showTour").click();p.screenshot(path=str(out/f"tour-{lang}-{width}-{height}.png"));ctx.close()
  browser.close()
 assert len(report)==6
 (out/"report.json").write_text(json.dumps({"status":"PASS","cases":report,"modelCalls":0},indent=2))
 print("CORRECTIVE_TOUR_POINTER_PASS",json.dumps(report))
finally:server.shutdown()
