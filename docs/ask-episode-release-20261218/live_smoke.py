"""Read-only production browser proof; no positive inference or real journal rows."""
import json,shutil,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
out=Path(sys.argv[1]);lock=json.loads((out/"lock-proof.json").read_text())
base="https://ukraine-air-alerts.netlify.app/"
rows=[]
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=shutil.which("google-chrome") or shutil.which("chromium"),headless=True,args=["--no-sandbox"])
 for lang,path,w,h in [("uk","",1440,1000),("en","en/",390,844)]:
  ctx=browser.new_context(viewport={"width":w,"height":h},timezone_id="Europe/Kyiv",reduced_motion="reduce")
  ctx.add_init_script("localStorage.setItem('air-alerts-intro-tour-v6','1')")
  p=ctx.new_page();errors=[];p.on("pageerror",lambda e:errors.append(str(e)))
  p.goto(base+path+"?v="+lock["id"],wait_until="domcontentloaded")
  p.wait_for_function("document.querySelector('#citySelect')?.options.length===23 && !!window.Chart?.getChart(document.getElementById('cityIntensityChart'))",timeout=90000)
  assert p.locator("html").get_attribute("lang")==lang
  assert p.locator("#kpiAlerts").inner_text().strip() not in ("","—")
  for sel in ("#askInlineQuestion","#askInlineSubmit","#askInline .ask-example:first-of-type"):
   p.locator(sel).click(trial=True,timeout=5000)
  assert "90" in p.locator("#askInlinePrivacy").inner_text()
  assert ("Запитання можна ставити різними мовами" if lang=="uk" else "You can ask questions in different languages") in p.locator("#askInlinePrivacy").inner_text()
  assert p.locator("script[src*='ask-inline.mjs']").get_attribute("src").endswith("20261218-episode-records1")
  assert p.locator("script[src*=\'app.js?\']").get_attribute("src").endswith("20261218-daily-integer1")
  assert p.locator("#askInlineResult").is_hidden()
  cfg=p.evaluate("async()=>await (await fetch('/ask-inline-config.json',{cache:'no-store'})).json()")
  assert cfg["endpoint"]=="https://air-alerts-ask-journal-prod.fototransistor.workers.dev/interpret"
  p.locator("#showTour").click();p.locator("#introTour").wait_for(state="visible")
  steps=0
  while p.locator("#introTour").is_visible():
   p.locator("#tourNext").click(trial=True,timeout=5000)
   p.locator("#tourNext").click();steps+=1
   if steps==1:
    p.locator("#askInline.tour-target").wait_for(state="visible")
    assert p.locator("#tourTitle").inner_text()==("Запитати дані" if lang=="uk" else "Ask the data")
   assert steps<=10
  assert steps==10
  assert not errors,errors
  p.screenshot(path=str(out/f"live-{lang}.png"))
  rows.append({"language":lang,"viewport":[w,h],"cities":23,"tourSteps":steps,"journalNotice":True,"endpoint":"production-journal","status":"PASS"})
  ctx.close()
 browser.close()
(out/"live-browser.json").write_text(json.dumps({"status":"PASS","cases":rows,"realModelCalls":0},indent=2))
print("MULTILINGUAL_LIVE_BROWSER_PASS",json.dumps(rows))
