// Real Cloudflare JS with official dummy key in a local, unpublished harness.
// The real site keys, Worker and D1 remain untouched.
import fs from 'node:fs';import assert from 'node:assert/strict';import {chromium} from 'playwright';
const [base,src,out]=process.argv.slice(2),client=fs.readFileSync(src,'utf8');
const code=client.slice(client.indexOf('function loadTurnstile(){'),client.indexOf('async function submit(){'));
assert.ok(code.includes("execution:'render'")&&!code.includes('ts.execute('));
const browser=await chromium.launch({headless:true,executablePath:process.env.PREVIEW_CHROME_PATH});
try{
 const page=await browser.newPage(),path=base+'__local_turnstile_test__.html';const errors=[];page.on('pageerror',e=>errors.push(String(e)));
 await page.route(path,r=>r.fulfill({contentType:'text/html',body:'<!doctype html><meta charset="utf-8"><div id="challenge" hidden></div><button id="submit">Test</button><output id="result"></output><script>let turnstileLoad=null,widget=null;const challenge=document.getElementById("challenge");'+code+';document.getElementById("submit").onclick=async()=>{try{const token=await getToken({siteKey:"1x00000000000000000000AA"});document.getElementById("result").textContent=token.includes("DUMMY.TOKEN")?"PASS":"UNEXPECTED"}catch{document.getElementById("result").textContent="FAIL"}finally{removeWidget()}};</script>'}));
 await page.goto(path);assert.equal(await page.locator('#challenge iframe').count(),0);
 await page.locator('#submit').click();await page.waitForFunction(()=>document.querySelector('#result').textContent!=='',{}, {timeout:50000});
 assert.equal(await page.locator('#result').textContent(),'PASS');assert.equal(await page.locator('#challenge iframe').count(),0);assert.deepEqual(errors,[]);
 fs.writeFileSync(out,JSON.stringify({status:'PASS',library:'Cloudflare real JS',key:'official local dummy',inferenceCalls:0,production:false},null,2));console.log('ASK_CLOUDFLARE_DUMMY_BROWSER_PASS');
}finally{await browser.close()}
