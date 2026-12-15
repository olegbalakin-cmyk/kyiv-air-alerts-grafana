import fs from 'node:fs';import path from 'node:path';import assert from 'node:assert/strict';import {chromium} from 'playwright';
const [base,out,expectedPath]=process.argv.slice(2),route='review-ask-2026-12-14/',ep='https://ask-journal-local-mock.workers.dev';
const browser=await chromium.launch({headless:true,executablePath:process.env.PREVIEW_CHROME_PATH});fs.mkdirSync(out,{recursive:true});
let checks=0;const eq=(a,b)=>{assert.deepEqual(a,b);checks++},ok=(a,m)=>{assert.ok(a,m);checks++};
const expected=JSON.parse(fs.readFileSync(expectedPath,'utf8')).expected.kyiv;
const normal={op:'total',city:'kyiv',metric:'count',from:'2026-10-01',to:'2026-10-31'},results=[],errors=[];
try{for(const [width,height,tag] of [[1440,1000,'desktop'],[390,844,'mobile']]){
 const page=await browser.newPage({viewport:{width,height},deviceScaleFactor:1});page.setDefaultTimeout(15000);page.on('pageerror',e=>errors.push(String(e)));await page.addInitScript(()=>{localStorage.setItem('air-alerts-intro-tour-v6','1');const real=window.setTimeout.bind(window);window.setTimeout=(fn,ms,...a)=>real(fn,window.__askHangChallenge&&ms===30000?400:ms,...a)});
 let mode='normal',calls=0,reportCalls=[],feedbackCalls=[],failReport=false,receipt=null,scriptLoads=0;
 await page.route('**/*',async r=>{
  const u=r.request().url(),method=r.request().method(),headers={'Access-Control-Allow-Origin':new URL(base).origin,'Access-Control-Allow-Methods':'POST, OPTIONS','Access-Control-Allow-Headers':'Content-Type'};
  if(u.includes('ask-inline-config.json'))return r.fulfill({contentType:'application/json',body:JSON.stringify({mode:'live',endpoint:ep+'/interpret',siteKey:'0xLOCALMOCKTESTKEY123456789',dataUrl:'data.json',origin:new URL(base).origin})});
  if(u.startsWith('https://challenges.cloudflare.com/turnstile/v0/api.js')){
   scriptLoads++;
   return r.fulfill({contentType:'application/javascript',body:"window.__askChallengeStats={render:0,execute:0,remove:0};let active=null;window.turnstile={render:(el,o)=>{if(o.execution!=='render'||o.appearance!=='execute'||o.retry!=='never'||o['refresh-timeout']!=='never')throw Error('wrong options');window.__askChallengeStats.render++;window.__askChallengeStats.execute++;active=o;const cb=active.callback;setTimeout(()=>{if(window.__askHangChallenge)return;if(window.__askFailChallenge)active['error-callback']();else cb('mock-token')},100);return 'mock-widget'},execute:()=>{throw Error('unexpected additional execution')},remove:()=>{window.__askChallengeStats.remove++;active=null}};window.onAskInlineTurnstileLoaded();"});
  }
  if(u.startsWith(ep+'/')){
   if(method==='OPTIONS')return r.fulfill({status:204,headers});
   const b=r.request().postDataJSON(),send=(status,body)=>r.fulfill({status,headers,contentType:'application/json',body:JSON.stringify(body)});
   if(u===ep+'/interpret'){
    eq(b.notice,'journal-v1');eq(Object.keys(b).sort(),['notice','question','token']);eq(b.token,'mock-token');calls++;receipt=calls.toString(16).padStart(64,'0');
    if(mode==='service_error')return send(503,{error:'unavailable_or_invalid_plan',receipt});
    const plan=mode==='ordinal'?{op:'last_clear_day',city:'kyiv'}:mode==='ordinal_wrong'?{op:'last_clear_day',city:'kyiv',ordinal:1}:mode==='ordinal_weekend'?{op:'last_clear_weekend',city:'kyiv',ordinal:2}:mode==='unsupported'?{op:'unsupported'}:mode==='longest'?{op:'longest_alert',city:'kyiv'}:mode==='coverage'?{...normal,from:'2020-01-01'}:normal;
    return send(200,{plan,asOf:'2026-12-15',receipt})
   }
   if(u===ep+'/report'){reportCalls.push(b);return send(failReport?503:200,{saved:!failReport})}
   if(u===ep+'/feedback'){feedbackCalls.push(b);return send(200,{saved:true})}
   throw Error('unexpected path')
  }
  return u.startsWith(base)?r.continue():r.abort();
 });
 for(const lang of ['uk','en']){
  const uk=lang==='uk';mode='normal';failReport=false;
  await page.goto(base+route+(uk?'':'en/'));await page.waitForFunction(()=>document.querySelector('#citySelect')?.options.length===23&&document.querySelector('#kpiAlerts')?.textContent.trim()!=='—'&&!!window.Chart?.getChart(document.getElementById('cityIntensityChart')));
  eq(await page.locator('html').getAttribute('lang'),lang);ok((await page.locator('#askInlinePrivacy').innerText()).includes(uk?'90 днів':'90 days'),'privacy notice');ok(await page.locator('#askInline').evaluate(e=>e.previousElementSibling.id==='kpiRangeNote'));ok(!await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth));
  const n=calls,initialReports=reportCalls.length,initialVotes=feedbackCalls.length,initialScripts=scriptLoads;
  const question=uk?'Скільки тривог у Києві у жовтні 2026 року?':'How many alerts in Kyiv in October 2026?';
  async function ask(text,kind,expectsResult=true){
   mode=kind;await page.locator('#askInlineQuestion').fill(text);await page.locator('#askInlineSubmit').click();
   if(expectsResult)await page.locator('#askInlineResult').waitFor({state:'visible'});else await page.waitForFunction(()=>!document.querySelector('#askInlineSubmit').disabled);
   await page.waitForFunction(()=>!document.querySelector('#askInlineSubmit').disabled);
  }
  async function expectReport(k,st,resultText=true){
   for(let i=0;i<60&&reportCalls.length<initialReports+k;i++)await page.waitForTimeout(100);
   eq(reportCalls.length,initialReports+k);const b=reportCalls.at(-1);eq(b.receipt,receipt);eq(b.status,st);eq(b.language,lang);
   if(resultText)eq(b.answer,await page.locator('#askInlineAnswer').innerText());else eq(b.answer,await page.locator('#askInlineStatus').innerText());
   ok(typeof b.generatedAt==='string'&&b.generatedAt.includes('2026'),'data revision');
  }
  const city=await page.locator('#citySelect').inputValue(),kpi=await page.locator('#kpiAlerts').innerText();
  // Neither editing the question nor choosing an example may start a widget
  // or make a model request. The next explicit submit is the only trigger.
  await page.locator('#askInlineQuestion').fill(question);
  await page.locator('#askInlineQuestion').press('End');
  await page.locator('#askInlineQuestion').press('Space');
  await page.locator('#askInlineQuestion').press('Backspace');
  await page.locator('#askInline .ask-example').first().click();
  eq(await page.locator('#askInlineQuestion').inputValue(),(await page.locator('#askInline .ask-example').first().innerText()).trim());
  await page.waitForTimeout(200);
  eq(scriptLoads,initialScripts);eq(calls,n);eq(reportCalls.length,initialReports);eq(await page.locator('#askInlineChallenge').isVisible(),false);
  eq(await page.evaluate(()=>window.__askChallengeStats??null),null);
  await page.locator('#askInlineQuestion').fill(question);mode='normal';
  // Duplicate submit events during the same in-flight operation are ignored.
  await page.locator('#askInlineForm').evaluate(f=>{f.requestSubmit();f.dispatchEvent(new Event('submit',{bubbles:true,cancelable:true}));f.dispatchEvent(new Event('submit',{bubbles:true,cancelable:true}))});
  await page.locator('#askInlineResult').waitFor({state:'visible'});await expectReport(1,'answered');eq(calls,n+1);eq(scriptLoads,initialScripts+1);eq(await page.evaluate(()=>window.__askChallengeStats),{render:1,execute:1,remove:1});ok((await page.locator('#askInlineAnswer').innerText()).includes('224'));
  const fb=page.locator('#askInline .ask-inline-feedback');await fb.waitFor({state:'visible'});eq(await fb.locator('button').count(),2);
  await fb.locator('button').last().click();await page.waitForFunction(()=>document.querySelector('.ask-inline-feedback span').textContent.includes(document.documentElement.lang==='uk'?'Дякуємо':'Thanks'));
  eq(feedbackCalls.length,initialVotes+1);eq(feedbackCalls.at(-1),{receipt,vote:-1});ok(await fb.locator('button').last().isDisabled());await page.locator('#askInline').scrollIntoViewIfNeeded();await page.screenshot({path:path.join(out,tag+'-'+lang+'-feedback.png')});
  await ask(uk?'Найдовша тривога в Києві з початку спостережень?':'Longest alert in Kyiv ever?','longest');await expectReport(2,'answered');ok((await page.locator('#askInlineAnswer').innerText()).includes(uk?'12 годин 44 хвилини':'12 hours 44 minutes'));
  await ask(uk?'Непідтримуване питання':'An unsupported question','unsupported');await expectReport(3,'unsupported');await fb.waitFor({state:'visible'});await fb.locator('button').last().click();await page.waitForFunction(()=>document.querySelector('.ask-inline-feedback span').textContent.includes(document.documentElement.lang==='uk'?'Дякуємо':'Thanks'));eq(feedbackCalls.length,initialVotes+2);
  await ask(question,'coverage');await expectReport(4,'coverage_gap');
  await ask(question,'service_error',false);await expectReport(5,'service_error',false);eq(await fb.isVisible(),false);
  failReport=true;await ask(question,'normal');await expectReport(6,'answered');eq(await page.locator('#askInlineResult').isVisible(),true);eq(await fb.isVisible(),false);
  eq(calls,n+6);eq(scriptLoads,initialScripts+1);eq(await page.evaluate(()=>window.__askChallengeStats),{render:6,execute:6,remove:6});
  // Failed challenge: no inference or journal request, and no auto retry.
  await page.evaluate(()=>window.__askFailChallenge=true);await ask(question,'normal',false);await page.waitForTimeout(200);
  eq(calls,n+6);eq(reportCalls.length,initialReports+6);eq(await page.evaluate(()=>window.__askChallengeStats),{render:7,execute:7,remove:7});eq(await page.locator('#askInlineChallenge').isVisible(),false);
  await page.evaluate(()=>window.__askFailChallenge=false);failReport=false;
  await ask(uk?'Коли у Києві був передостанній день без тривог?':'When was the second-to-last alert-free day in Kyiv?','ordinal');await expectReport(7,'answered');
  const second=await page.locator('#askInlineAnswer').innerText();
  const date=d=>{const [y,m,day]=d.split('-').map(Number);return day+' '+(uk?['січня','лютого','березня','квітня','травня','червня','липня','серпня','вересня','жовтня','листопада','грудня']:['January','February','March','April','May','June','July','August','September','October','November','December'])[m-1]+' '+y+(uk?' року':'')};
  ok(second.includes(uk?'Передостанній':'second-to-last'));ok(second.includes(date(expected.days[1])));ok(!second.split('\n')[0].includes(date(expected.days[0])));
  await ask(uk?'Коли був третій з кінця день без тривог у Києві?':'Third most recent alert-free day in Kyiv?','ordinal_wrong');await expectReport(8,'answered');ok((await page.locator('#askInlineAnswer').innerText()).includes(date(expected.days[2])));
  eq(calls,n+8);eq(await page.evaluate(()=>window.__askChallengeStats),{render:9,execute:9,remove:9});
  await page.evaluate(()=>window.__askHangChallenge=true);
  await page.locator('#askInlineQuestion').fill(question);await page.locator('#askInlineSubmit').click();
  await page.waitForFunction(()=>document.querySelector('#askInlineStatus').textContent.includes(document.documentElement.lang==='uk'?'Перевірка безпеки':'Security check'));
  await page.waitForFunction(()=>!document.querySelector('#askInlineSubmit').disabled);
  ok((await page.locator('#askInlineStatus').innerText()).includes(uk?'Не вдалося завершити перевірку':'The security check did not finish'));
  eq(calls,n+8);eq(reportCalls.length,initialReports+8);eq(await page.evaluate(()=>window.__askChallengeStats),{render:10,execute:10,remove:10});eq(await page.locator('#askInlineChallenge').isVisible(),false);
  await page.evaluate(()=>window.__askHangChallenge=false);
  await ask(question,'normal');await expectReport(9,'answered');eq(calls,n+9);eq(await page.evaluate(()=>window.__askChallengeStats),{render:11,execute:11,remove:11});
  eq(await page.locator('#citySelect').inputValue(),city);eq(await page.locator('#kpiAlerts').innerText(),kpi);eq(await page.locator('#askInlineChallenge').isVisible(),false);
  results.push({lang,viewport:tag,reports:9,votes:2,status:'PASS'});
 }
 await page.close()
}eq(errors,[]);fs.writeFileSync(path.join(out,'browser-proof.json'),JSON.stringify({status:'PASS',checks,results,realModelCalls:0,network:'local mocks only'},null,2));console.log('ASK_CHALLENGE_RECOVERY_BROWSER_PASS',checks);
}finally{await browser.close()}
