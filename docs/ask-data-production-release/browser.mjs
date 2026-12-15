import assert from 'node:assert/strict';import fs from 'node:fs';import path from 'node:path';import {chromium} from 'playwright';
const [base,out,expectedPath,dataDir,chartPath]=process.argv.slice(2),route='';let checks=0;const results=[],errors=[];const ok=(v,m)=>{assert.ok(v,m);checks++},eq=(a,b)=>{assert.equal(a,b);checks++};
const browser=await chromium.launch({headless:true,...(process.env.PREVIEW_CHROME_PATH?{executablePath:process.env.PREVIEW_CHROME_PATH}:{})});fs.mkdirSync(out,{recursive:true});
const endpoint='https://ask-data-local-test.workers.dev/interpret';
const expected=JSON.parse(fs.readFileSync(expectedPath,'utf8'));const raw='https://raw.githubusercontent.com/olegbalakin-cmyk/kyiv-air-alerts-grafana/site-prod/kyiv-air-alerts-grafana/data/';
const plan={op:'total',city:'kyiv',metric:'count',from:'2026-10-01',to:'2026-10-31'};
try{for(const [width,height,tag] of [[1440,1000,'desktop'],[390,844,'mobile']]){
 const page=await browser.newPage({viewport:{width,height},deviceScaleFactor:1});page.setDefaultTimeout(15000);page.setDefaultNavigationTimeout(20000);
 page.on('pageerror',e=>errors.push(String(e)));await page.addInitScript(()=>localStorage.setItem('air-alerts-intro-tour-v6','1'));
 let calls=0,mode='ok',lastQuestion='',fixtureRequests=0,widgetCalls=0,blockChallenge=false;
 await page.route('**/*',async r=>{
  const u=r.request().url();
  if(u.includes('ask-inline-fixture.json')){fixtureRequests++;return r.abort()}
  if(u.includes('ask-inline-config.json'))return r.fulfill({contentType:'application/json',body:JSON.stringify({mode:'live',endpoint,siteKey:'0xLOCALMOCKTESTKEY123456789',dataUrl:raw+'dashboard_data.json',origin:new URL(base).origin})});
  if(u.startsWith('https://challenges.cloudflare.com/turnstile/v0/api.js')){widgetCalls++;return r.fulfill({contentType:'application/javascript',body:"window.turnstile={render:(el,o)=>{queueMicrotask(()=>window.__askMockChallengeFail?o['error-callback']():o.callback('local-mock-token'));return 'mock-widget'},remove:()=>{}};window.onAskInlineTurnstileLoaded();"})}
  if(u===endpoint){if(r.request().method()==='OPTIONS')return r.fulfill({status:204,headers:{'Access-Control-Allow-Origin':new URL(base).origin,'Access-Control-Allow-Methods':'POST, OPTIONS','Access-Control-Allow-Headers':'Content-Type'}});
   calls++;const b=r.request().postDataJSON();lastQuestion=b.question;assert.equal(b.token,'local-mock-token');assert.deepEqual(Object.keys(b).sort(),['question','token']);
   const body=mode==='month'?{asOf:'2026-12-15',plan:{...plan,from:'2026-12-01',to:'2026-12-14'}}:mode==='ok'?{plan}:mode==='unsupported'?{plan:{op:'unsupported'}}:mode==='coverage'?{plan:{...plan,from:'2020-01-01'}}:{error:mode};
   return r.fulfill({status:mode==='rate_limit'?429:mode==='service'?503:200,headers:{'Access-Control-Allow-Origin':new URL(base).origin},contentType:'application/json',body:JSON.stringify(body)})
  }
  if(u.startsWith(raw)){const file=u.slice(raw.length).split('?')[0];assert.match(file,/^[a-zA-Z0-9._-]+\.json$/);return r.fulfill({path:path.join(dataDir,file),contentType:'application/json',headers:{'Access-Control-Allow-Origin':'*'}})}
  if(u==='https://cdn.jsdelivr.net/npm/chart.js@4.4.7/dist/chart.umd.min.js')return r.fulfill({path:chartPath,contentType:'application/javascript'});
  return u.startsWith(base)?r.continue():r.abort();
 });
 for(const lang of ['uk','en']){
  const uk=lang==='uk';mode='ok';await page.goto(base+route+(uk?'':'en/'));await page.waitForFunction(()=>document.querySelector('#citySelect')?.options.length===23&&document.querySelector('#kpiAlerts')?.textContent.trim()!=='—'&&!!window.Chart?.getChart(document.getElementById('cityIntensityChart')));
  eq(await page.locator('html').getAttribute('lang'),lang);ok(await page.locator('#askInline').evaluate(e=>e.previousElementSibling.id==='kpiRangeNote'&&e.nextElementSibling.classList.contains('chart-grid')));
  eq(await page.locator('#askInline .ask-example').count(),2);eq(await page.locator('#askInlineResult').isVisible(),false);eq(await page.locator('#askInlineChallenge').isVisible(),false);
  ok(!(await page.locator('#askInline').innerText()).match(/перевірені приклади|після підключення ШІ|verified examples|AI not connected/i),'no disconnected text');
  const panelBox=await page.locator('#askInline').boundingBox();ok(panelBox.height<(width>620?200:330),'compact '+panelBox.height);ok(!await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth));
  const n=calls,initialWidgetCalls=widgetCalls;await page.screenshot({path:path.join(out,tag+'-'+lang+'-initial.png')});eq(widgetCalls,initialWidgetCalls);
  const city=await page.locator('#citySelect').inputValue(),kpi=await page.locator('#kpiAlerts').innerText(),novel=uk?'Скільки тривог почалося в столиці за жовтень 2026 року?':'How many alerts began in the capital throughout October 2026?';
  await page.locator('#askInlineQuestion').fill(novel);await page.locator('#askInlineSubmit').click();await page.locator('#askInlineResult').waitFor({state:'visible'});eq(calls,n+1);eq(lastQuestion,novel);eq(await page.locator('#askInlineAnswer').innerText(),expected[lang].october);
  eq(await page.locator('#askInlineSource').innerText(),expected[lang].source);
  eq(await page.locator('#citySelect').inputValue(),city);eq(await page.locator('#kpiAlerts').innerText(),kpi);eq(await page.locator('#askInlineChallenge').isVisible(),false);
  await page.locator('#askInline').scrollIntoViewIfNeeded();await page.screenshot({path:path.join(out,tag+'-'+lang+'-answer.png')});
  mode='month';const monthQuestion=uk?'Скільки повітряних тривог почалося в Києві у грудні 2026 року?':'How many alerts began in Kyiv in December 2026?';
  await page.locator('#askInlineQuestion').fill(monthQuestion);await page.locator('#askInlineSubmit').click();await page.locator('#askInlineResult').waitFor({state:'visible'});
  eq(calls,n+2);eq(lastQuestion,monthQuestion);
  const monthly=await page.locator('#askInlineAnswer').innerText();eq(monthly,expected[lang].month);eq(await page.locator('#askInlineSource').innerText(),expected[lang].source);
  await page.screenshot({path:path.join(out,tag+'-'+lang+'-current-month.png')});
  mode='rate_limit';await page.locator('#askInlineSubmit').click();await page.waitForFunction(()=>document.querySelector('#askInlineStatus').textContent.includes(document.documentElement.lang==='uk'?'ліміт':'limit'));eq(calls,n+3);eq(await page.locator('#askInlineResult').isVisible(),false);
  mode='ok';await page.evaluate(()=>window.__askMockChallengeFail=true);await page.locator('#askInlineSubmit').click();await page.waitForFunction(()=>document.querySelector('#askInlineStatus').textContent.includes(document.documentElement.lang==='uk'?'перевірку безпеки':'security check did not succeed'));eq(calls,n+3);await page.evaluate(()=>window.__askMockChallengeFail=false);
  mode='unsupported';await page.locator('#askInlineSubmit').click();await page.locator('#askInlineResult').waitFor({state:'visible'});ok((await page.locator('#askInlineAnswer').innerText()).includes(uk?'не можу відповісти':'cannot answer'));eq(calls,n+4);
  mode='coverage';await page.locator('#askInlineSubmit').click();await page.locator('#askInlineResult').waitFor({state:'visible'});ok((await page.locator('#askInlineAnswer').innerText()).includes(uk?'Немає повного покриття':'do not cover'));eq(calls,n+5);
  await page.locator('#showTour').click();await page.locator('#tourNext').click();await page.locator('#askInline.tour-target').waitFor({state:'visible'});eq(await page.locator('#tourTitle').innerText(),uk?'Запитати дані':'Ask the data');ok(!(await page.locator('#tourText').innerText()).match(/тестовій версії|підключення ШІ|in this preview|when AI is connected/i),'clean tutorial');await page.locator('#tourClose').click();
  eq(fixtureRequests,0);results.push({viewport:tag,language:lang,status:'PASS'});
 }
 await page.close()
}assert.deepEqual(errors,[]);checks++;fs.writeFileSync(path.join(out,'proof.json'),JSON.stringify({status:'PASS',checks,realModelCalls:0,turnstile:'MOCKED_BROWSER_ONLY',results},null,2));console.log('ASK_LIVE_UI_BROWSER_PASS '+checks);
}finally{await browser.close()}
