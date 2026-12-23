import fs from 'node:fs';
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
import {chromium} from 'playwright';
import * as n from './ask-inline-core.mjs';
const [site,w,proof]=process.argv.slice(2),read=f=>JSON.parse(fs.readFileSync(site+'/'+f));
const {default:worker}=await import(pathToFileURL(w).href);
const idx=n.fromDashboard(read('data.json')),actual=read('site_derived.json');
let modelCalls=0,protectionCalls=0;
globalThis.fetch=async()=>{protectionCalls++;return Response.json({success:true,action:'ask_data',hostname:'example.org'})};
const env={AI:{run:async()=>{modelCalls++;return {response:'{"op":"clarify","field":"city"}'}}},ALLOWED_ORIGIN:'https://example.org',TURNSTILE_HOSTNAME:'example.org',TURNSTILE_SECRET:'mock',ASK_RATE:{limit:async()=>({success:true})}};
async function ask(question){
 const r=await worker.fetch(new Request('https://example.org/interpret',{method:'POST',headers:{Origin:env.ALLOWED_ORIGIN,'Content-Type':'application/json','CF-Connecting-IP':'192.0.2.1'},body:JSON.stringify({token:'test',notice:'journal-v1',question})}),env,{waitUntil(){}});return await r.json()
}
const browser=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox']});
const base='http://127.0.0.1:8123/kyiv-air-alerts-grafana/review-ask-2026-12-14/',ep='https://mock.workers.dev',headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Methods':'POST, OPTIONS','Access-Control-Allow-Headers':'Content-Type'};
let cases=0;
try{
 for(const lang of ['uk','en']){
  const page=await browser.newPage({viewport:{width:lang==='uk'?1440:390,height:900}});
  await page.addInitScript(()=>localStorage.setItem('air-alerts-intro-tour-v6','1'));
  await page.route('**/*',async r=>{
   const u=r.request().url();
   if(u.includes('ask-inline-config.json'))return r.fulfill({json:{mode:'live',endpoint:ep+'/interpret',siteKey:'0xLOCALMOCKTESTKEY123456789',dataUrl:'data.json',origin:new URL(base).origin}});
   if(u.startsWith('https://challenges.cloudflare.com/turnstile/v0/api.js'))return r.fulfill({contentType:'application/javascript',body:"window.turnstile={render:(el,o)=>{setTimeout(()=>o.callback('mock-token'),50);return 'mock'},remove:()=>{}};window.onAskInlineTurnstileLoaded();"});
   if(u.startsWith(ep)){
    if(r.request().method()==='OPTIONS')return r.fulfill({status:204,headers});
    if(!u.endsWith('/interpret'))return r.fulfill({json:{saved:true},headers});
    const b=r.request().postDataJSON();return r.fulfill({headers,json:{...await ask(b.question),requestId:b.requestId}})
   }
   return u.startsWith('http://127.0.0.1:8123/')?r.continue():r.abort()
  });
  await page.goto(base+(lang==='uk'?'':'en/'));await page.waitForSelector('.ask-example[data-example-id]');
  const casesToTry=[];
  for(const [city,loc,en] of [['kyiv','Києві','Kyiv'],['lviv','Львові','Lviv'],['kharkiv','Харкові','Kharkiv']]){
   for(const [op,ukadj,enadj] of [['shortest_alert','найкоротша','shortest'],['longest_alert','найдовша','longest'],['first_alert','перша','first'],['last_alert','остання','last']]){
    const question=lang==='uk'?`Коли була ${ukadj} тривога в ${loc}?`:`When was the ${enadj} air raid alert in ${en}?`;
    casesToTry.push([city,question,op])
   }
  }
  for(const [city,question,op] of casesToTry){
   await page.fill('#askInlineQuestion',question);await page.click('#askInlineSubmit');
   const expected=n.formatResult(n.execute(idx,{op,city},actual),lang,false);
   await page.waitForFunction(t=>document.querySelector('#askInlineAnswer').textContent===t,expected,{timeout:15000});
   await page.waitForFunction(()=>!document.querySelector('#askInlineSubmit').disabled,{timeout:15000});
   if(city==='kyiv')await page.locator('#askInline').screenshot({path:proof+'/'+lang+'-'+op+'.png'});
   console.log('ACTUAL_BROWSER_PASS',lang,city,op);cases++;
  }
  await page.close()
 }
 assert.equal(cases,24);assert.equal(modelCalls,0);assert.equal(protectionCalls,24)
}finally{await browser.close()}
console.log('ACTUAL_BROWSER_CASES_PASS',cases)
