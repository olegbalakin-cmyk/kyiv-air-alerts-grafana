"""Real browser CORS and protected-route proof, synchronously capturing each response."""
import json,shutil,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
out=Path(sys.argv[1]);origin="https://ukraine-air-alerts.netlify.app"
ep="https://air-alerts-ask-journal-prod.fototransistor.workers.dev"
cases=[
 ("missing","/interpret",{},400,"invalid_question"),
 ("invalid","/interpret",{"question":"Synthetic negative protection proof","token":"invalid-token-for-negative-test","notice":"journal-v1","requestId":"b"*32},403,"challenge"),
 ("report","/report",{},409,None),
 ("feedback","/feedback",{},409,None),
]
results={}
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=shutil.which("google-chrome") or shutil.which("chromium"),headless=True,args=["--no-sandbox"])
 try:
  p=browser.new_page();p.goto(origin+"/",wait_until="domcontentloaded")
  assert p.url.startswith(origin+"/")
  for label,path,body,status,error in cases:
   url=ep+path
   # Synchronous response expectation prevents dropping the last event.
   # The browser itself enforces the non-simple JSON POST CORS preflight.
   with p.expect_response(lambda r:r.url==url and r.request.method=="POST",timeout=30000) as event:
    actual=p.evaluate("""async ({url,body})=>{const r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body),credentials:'omit',signal:AbortSignal.timeout(20000)});return {status:r.status,error:(await r.json()).error}}""",{"url":url,"body":body})
   response=event.value
   allowed=response.all_headers().get("access-control-allow-origin")
   assert actual["status"]==response.status==status,(label,actual,response.status)
   assert allowed==origin,(label,allowed)
   if error is not None:assert actual["error"]==error,(label,actual)
   results[label]={**actual,"allowed":allowed,"browserReadJSON":True}
  assert len(results)==4
  (out/"negative.json").write_text(json.dumps({"status":"PASS","results":results,"browserEnforcedPreflight":True,"realModelCalls":0},indent=2))
  print("MULTILINGUAL_PRODUCTION_BROWSER_PROTECTION_PASS",json.dumps(results))
 finally:browser.close()
