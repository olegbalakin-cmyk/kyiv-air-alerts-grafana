import fs from 'node:fs';import assert from 'node:assert/strict';import {chromium} from 'playwright';
const out=process.argv[2],config=JSON.parse(fs.readFileSync(out+'/config.json','utf8')),origin=config.origin;
const browser=await chromium.launch({headless:true,...(process.env.PREVIEW_CHROME_PATH?{executablePath:process.env.PREVIEW_CHROME_PATH}:{})});
const page=await browser.newPage();page.setDefaultTimeout(20000);
const network=[];page.on('response',async r=>{if(r.url()===config.endpoint){let body='';try{body=(await r.text()).slice(0,200)}catch{}const h=await r.allHeaders();network.push({method:r.request().method(),status:r.status(),headers:Object.fromEntries(Object.entries(h).filter(([k])=>['server','content-type','cf-ray','cf-mitigated','access-control-allow-origin','via'].includes(k))),body})}});
try{
 await page.goto(origin+'/kyiv-air-alerts-grafana/ask/',{waitUntil:'domcontentloaded'});
 assert.equal(new URL(page.url()).origin,origin);
 // Normal browser requests from the allowed origin, with no challenge token or
 // a deliberately invalid token. Never attempt to pass a real CAPTCHA automatically.
 const checks=await page.evaluate(async endpoint=>{
  async function send(body){try{const r=await fetch(endpoint,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body),credentials:'omit',signal:AbortSignal.timeout(15000)});return {status:r.status,body:(await r.text()).slice(0,200)}}catch(e){return {error:e.name+': '+e.message}}}
  return {missingToken:await send({}),invalidToken:await send({question:'How many alerts in Kyiv in October 2026?',token:'invalid-token-for-negative-test'})}
 },config.endpoint);
 await page.waitForTimeout(300);
 console.log('ASK_BROWSER_ROUTE_RESULT',JSON.stringify({checks,network}));
 const pass=checks.missingToken.status===400&&JSON.parse(checks.missingToken.body).error==='invalid_question'&&checks.invalidToken.status===403&&JSON.parse(checks.invalidToken.body).error==='challenge';
 fs.writeFileSync(out+'/browser-route-proof.json',JSON.stringify({status:pass?'PROTECTED_ENDPOINT_PASS':'HTTP_ROUTE_BLOCKED',checks,network,realModelCalls:0},null,2));
 if(!pass)process.exitCode=1;else console.log('ASK_PROTECTED_BROWSER_ROUTE_PASS');
}finally{await browser.close()}
