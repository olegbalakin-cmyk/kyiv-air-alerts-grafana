import fs from 'node:fs';import path from 'node:path';import assert from 'node:assert/strict';import {chromium} from 'playwright';
import {EXAMPLES} from './examples.mjs';
const [base,out]=process.argv.slice(2);
fs.mkdirSync(out,{recursive:true});
const b=await chromium.launch({headless:true,executablePath:process.env.PREVIEW_CHROME_PATH});
const report=[];let checks=0;const eq=(a,c)=>{assert.deepEqual(a,c);checks++},ok=(a,m)=>{assert.ok(a,m);checks++};
try{
 for(const [w,h,tag] of [[1440,1000,'desktop'],[390,844,'mobile']]){
  for(const lang of ['uk','en']){
   const ctx=await b.newContext({viewport:{width:w,height:h},reducedMotion:'reduce'});const p=await ctx.newPage();
   await p.addInitScript(()=>localStorage.setItem('air-alerts-intro-tour-v6','1'));
   let forbidden=[];const pairs=new Set();
   await ctx.route('**/*',r=>{const u=r.request().url();
    if(/workers\.dev|challenges\.cloudflare\.com/.test(u)){forbidden.push(u);return r.abort()}
    if(u.startsWith(base))return r.continue();
    return r.abort()
   });
   for(let i=0;i<6;i++){
    await p.goto(base+'review-ask-2026-12-14/'+(lang==='en'?'en/':''),{waitUntil:'domcontentloaded'});
    await p.waitForFunction(()=>[...document.querySelectorAll('#askInline .ask-example')].every(e=>e.dataset.exampleId)&&document.querySelectorAll('#askInline .ask-example').length===2);
    const buttons=p.locator('#askInline .ask-example');eq(await buttons.count(),2);
    const items=await buttons.evaluateAll(els=>els.map(e=>({id:e.dataset.exampleId,text:e.textContent.trim(),type:e.type})));
    eq(new Set(items.map(x=>x.id)).size,2);pairs.add(items.map(x=>x.id).join('/'));
    for(let k=0;k<2;k++){
     const x=items[k],ex=EXAMPLES.find(e=>e.id===x.id);ok(ex);eq(x.text,ex[lang]);eq(x.type,'button');
     await buttons.nth(k).click();eq(await p.locator('#askInlineQuestion').inputValue(),x.text);
     eq(await p.locator('#askInlineChallenge').isVisible(),false);
    }
    eq(await p.locator('#askInlineResult').isVisible(),false);
    ok(!await p.locator('#askInline').evaluate(e=>e.scrollWidth>e.clientWidth+1),'panel overflow');
    if(i===5){await p.locator('#askInline').scrollIntoViewIfNeeded();await p.screenshot({path:path.join(out,tag+'-'+lang+'.png')})}
   }
   ok(pairs.size>1,'examples did not vary across six page loads');eq(forbidden,[]);
   report.push({lang,viewport:tag,loads:6,distinctOrderedPairs:pairs.size,autoInferenceCalls:0,status:'PASS'});
   await ctx.close();
  }
 }
 fs.writeFileSync(path.join(out,'report.json'),JSON.stringify({status:'PASS',checks,cases:report,realModelCalls:0},null,2));
 console.log('ASK_RANDOM_EXAMPLES_BROWSER_PASS',checks);
}finally{await b.close()}
