"""Actual browser-origin negative tests. Never bypass Turnstile or call the model."""
import json,shutil,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
out=Path(sys.argv[1]);origin="https://ukraine-air-alerts.netlify.app"
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=shutil.which("google-chrome") or shutil.which("chromium"),headless=True,args=["--no-sandbox"])
 try:
  p=browser.new_page();p.goto(origin+"/",wait_until="domcontentloaded")
  assert p.url.startswith(origin+"/")
  results=p.evaluate("""async () => {
    const ep='https://air-alerts-ask-journal-prod.fototransistor.workers.dev';
    async function req(path,body){const r=await fetch(ep+path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body),credentials:'omit',signal:AbortSignal.timeout(20000)});return {status:r.status,error:(await r.json()).error,allowed:r.headers.get('access-control-allow-origin')}}
    return {missing:await req('/interpret',{}),invalid:await req('/interpret',{question:'Synthetic negative protection proof',token:'invalid-token-for-negative-test',notice:'journal-v1',requestId:'b'.repeat(32)}),report:await req('/report',{}),feedback:await req('/feedback',{})};
  }""")
  assert results["missing"]["status"]==400 and results["missing"]["error"]=="invalid_question"
  assert results["invalid"]["status"]==403 and results["invalid"]["error"]=="challenge"
  assert results["report"]["status"]==409 and results["feedback"]["status"]==409
  assert all(r["allowed"]==origin for r in results.values())
  (out/"negative.json").write_text(json.dumps({"status":"PASS","results":results,"realModelCalls":0},indent=2))
  print("MULTILINGUAL_PRODUCTION_BROWSER_PROTECTION_PASS")
 finally:browser.close()
