"""Actual browser-origin negative tests. Never bypass Turnstile or call the model."""
import json,shutil,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
out=Path(sys.argv[1]);origin="https://ukraine-air-alerts.netlify.app"
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=shutil.which("google-chrome") or shutil.which("chromium"),headless=True,args=["--no-sandbox"])
 try:
  p=browser.new_page();network=[]
  ep="https://air-alerts-ask-journal-prod.fototransistor.workers.dev"
  def observe(response):
   if response.url.startswith(ep+"/"):
    network.append({"path":response.url[len(ep):],"method":response.request.method,"status":response.status,"allowed":response.all_headers().get("access-control-allow-origin")})
  p.on("response",observe)
  p.goto(origin+"/",wait_until="domcontentloaded")
  assert p.url.startswith(origin+"/")
  results=p.evaluate("""async () => {
    const ep='https://air-alerts-ask-journal-prod.fototransistor.workers.dev';
    async function req(path,body){const r=await fetch(ep+path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body),credentials:'omit',signal:AbortSignal.timeout(20000)});return {status:r.status,error:(await r.json()).error}}
    return {missing:await req('/interpret',{}),invalid:await req('/interpret',{question:'Synthetic negative protection proof',token:'invalid-token-for-negative-test',notice:'journal-v1',requestId:'b'.repeat(32)}),report:await req('/report',{}),feedback:await req('/feedback',{})};
  }""")
  assert results["missing"]["status"]==400 and results["missing"]["error"]=="invalid_question"
  assert results["invalid"]["status"]==403 and results["invalid"]["error"]=="challenge"
  assert results["report"]["status"]==409 and results["feedback"]["status"]==409
  # Access-Control-Allow-Origin is not a CORS-safelisted response header:
  # page JS cannot read it unless exposed. Read it via Playwright network events.
  posts=[r for r in network if r["method"]=="POST"]
  assert [(r["path"],r["status"]) for r in posts]==[("/interpret",400),("/interpret",403),("/report",409),("/feedback",409)],posts
  assert all(r["allowed"]==origin for r in posts),posts
  preflight=[r for r in network if r["method"]=="OPTIONS"]
  assert preflight and all(r["status"]==204 and r["allowed"]==origin for r in preflight),preflight
  (out/"negative.json").write_text(json.dumps({"status":"PASS","results":results,"network":network,"realModelCalls":0},indent=2))
  print("MULTILINGUAL_PRODUCTION_BROWSER_PROTECTION_PASS")
 finally:browser.close()
