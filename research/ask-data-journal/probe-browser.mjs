import fs from 'node:fs';import assert from 'node:assert/strict';import {chromium} from 'playwright';
const out=process.argv[2],phase=process.argv[3],origin='https://olegbalakin-cmyk.github.io';
const browser=await chromium.launch({headless:true,executablePath:process.env.PREVIEW_CHROME_PATH});
try{
 const page=await browser.newPage();await page.goto(origin+'/kyiv-air-alerts-grafana/ask/',{waitUntil:'domcontentloaded'});assert.equal(new URL(page.url()).origin,origin);
 if(phase==='proof'){
  const key=fs.readFileSync(out+'/../native-proof-key','utf8');
  const endpoint='https://air-alerts-ask-journal-native-proof.fototransistor.workers.dev/proof';
  // Actual normal browser-origin request; no AI and no automated CAPTCHA.
  const result=await page.evaluate(async({key,endpoint})=>{const r=await fetch(endpoint,{method:'POST',headers:{Authorization:'Bearer '+key,'Content-Type':'application/json'},body:'{}',signal:AbortSignal.timeout(25000)});return {status:r.status,body:await r.json()}},{key,endpoint});
  assert.equal(result.status,200,JSON.stringify(result.body));assert.equal(result.body.status,'PASS');assert.ok(result.body.checks>=18&&result.body.empty===true);
  fs.writeFileSync(out+'/native-proof.json',JSON.stringify(result.body,null,2));console.log('ASK_NATIVE_JOURNAL_PASS',result.body.checks);
 }else{
  const cfg=JSON.parse(fs.readFileSync(out+'/config.json','utf8'));
  const checks=await page.evaluate(async endpoint=>{async function post(path,body){const r=await fetch(new URL(path,endpoint),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body),signal:AbortSignal.timeout(15000)});return {status:r.status,body:await r.json()}}return {
   oldClient:await post('/interpret',{question:'Historical question',token:'invalid-token'}),
   invalidChallenge:await post('/interpret',{notice:'journal-v1',question:'Historical question',token:'invalid-token-for-negative-test'}),
   invalidReceipt:await post('/report',{receipt:'a'.repeat(64),status:'answered',answer:'Synthetic',release:null,generatedAt:null,language:'en'}),
   feedbackWithoutReceipt:await post('/feedback',{receipt:'a'.repeat(64),vote:1}),
   noAdminRead:await post('/admin',{})
  }},cfg.endpoint);
  assert.equal(checks.oldClient.status,400);assert.equal(checks.invalidChallenge.status,403);assert.equal(checks.invalidChallenge.body.error,'challenge');
  assert.equal(checks.invalidReceipt.status,409);assert.equal(checks.feedbackWithoutReceipt.status,409);assert.equal(checks.noAdminRead.status,405);
  fs.writeFileSync(out+'/negative-proof.json',JSON.stringify({status:'PASS',checks,realModelCalls:0},null,2));console.log('ASK_JOURNAL_REAL_ORIGIN_NEGATIVE_PASS',5);
 }
}finally{await browser.close()}
