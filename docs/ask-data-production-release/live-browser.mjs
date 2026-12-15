import fs from 'node:fs';import assert from 'node:assert/strict';import {chromium} from 'playwright';
const out=process.argv[2],base='https://ukraine-air-alerts.netlify.app/',results=[],errors=[];
const browser=await chromium.launch({headless:true,executablePath:process.env.PREVIEW_CHROME_PATH});
try{for(const [lang,rel,width,height] of [['uk','',1440,1000],['en','en/',390,844]]){
 const p=await browser.newPage({viewport:{width,height},timezoneId:'Europe/Kyiv'});p.setDefaultTimeout(20000);
 p.on('pageerror',e=>errors.push(String(e)));await p.addInitScript(()=>localStorage.setItem('air-alerts-intro-tour-v6','1'));
 await p.goto(base+rel+'?v=20261215-ask-production1',{waitUntil:'domcontentloaded'});
 assert.equal(await p.locator('html').getAttribute('lang'),lang);
 await p.waitForFunction(()=>document.querySelector('#citySelect')?.options.length===23&&document.querySelector('#kpiAlerts')?.textContent.trim()!=='—'&&!!window.Chart?.getChart(document.getElementById('cityIntensityChart')),{},{timeout:60000});
 assert.ok(await p.locator('#askInline').evaluate(e=>e.previousElementSibling.id==='kpiRangeNote'&&e.nextElementSibling.classList.contains('chart-grid')));
 assert.equal(await p.locator('#askInline .ask-example').count(),2);assert.equal(await p.locator('#askInlineResult').isVisible(),false);assert.equal(await p.locator('#askInlineChallenge').isVisible(),false);
 assert.ok(!(await p.locator('#askInline').innerText()).match(/перевірені приклади|після підключення ШІ|verified examples|AI not connected/i));
 assert.ok(!await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth));
 const cfg=await p.evaluate(async()=>await (await fetch('/ask-inline-config.json',{cache:'no-store'})).json());assert.equal(cfg.origin,new URL(base).origin);assert.equal(cfg.mode,'live');assert.equal(cfg.endpoint,'https://air-alerts-ask-data-prod.fototransistor.workers.dev/interpret');
 await p.locator('#askInline').scrollIntoViewIfNeeded();await p.screenshot({path:out+'/production-'+lang+'.png'});
 await p.locator('#showTour').click();await p.locator('#tourNext').click();await p.locator('#askInline.tour-target').waitFor({state:'visible'});assert.equal(await p.locator('#tourTitle').innerText(),lang==='uk'?'Запитати дані':'Ask the data');assert.ok(!(await p.locator('#tourText').innerText()).match(/тестовій версії|підключення ШІ|in this preview|when AI is connected/i));
 await p.locator('#tourClose').click();results.push({lang,viewport:[width,height],cities:23,status:'PASS'});await p.close();
 }assert.deepEqual(errors,[]);fs.writeFileSync(out+'/live-browser.json',JSON.stringify({status:'PASS',results,realModelCalls:0},null,2));console.log('ASK_PRODUCTION_LIVE_BROWSER_PASS',results.length);
}finally{await browser.close()}
