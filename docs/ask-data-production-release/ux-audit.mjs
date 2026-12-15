import fs from 'node:fs';import assert from 'node:assert/strict';import {chromium} from 'playwright';
const out=process.argv[2],base='https://ukraine-air-alerts.netlify.app/',old='https://6b17c12162032dc4df20ecc1--ukraine-air-alerts.netlify.app/',newDeploy='https://6b21033a428d5f71e0b06fb2--ukraine-air-alerts.netlify.app/';
const browser=await chromium.launch({headless:true,executablePath:process.env.PREVIEW_CHROME_PATH}),results=[];
try {
 for(const [lang,rel,width,height] of [['uk','',1440,1000],['en','en/',390,844]]){
  const p=await browser.newPage({viewport:{width,height},timezoneId:'Europe/Kyiv'});p.setDefaultTimeout(15000);
  const errors=[];p.on('pageerror',e=>errors.push(String(e)));await p.addInitScript(()=>localStorage.setItem('air-alerts-intro-tour-v6','1'));
  await p.goto(base+rel+'?v=20261215-ask-ux-audit',{waitUntil:'domcontentloaded'});
  await p.waitForFunction(()=>document.querySelector('#citySelect')?.options.length===23&&document.querySelector('#kpiAlerts')?.textContent.trim()!=='—'&&!!window.Chart?.getChart(document.getElementById('cityIntensityChart')),{},{timeout:45000});
  assert.equal(await p.locator('html').getAttribute('lang'),lang);
  assert.ok(await p.locator('#askInline').evaluate(e=>e.previousElementSibling.id==='kpiRangeNote'&&e.nextElementSibling.classList.contains('chart-grid')));
  assert.equal(await p.locator('#askInline .ask-example').count(),2);assert.equal(await p.locator('#askInlineResult').isVisible(),false);
  assert.ok(!(await p.locator('#askInline').innerText()).match(/перевірені приклади|після підключення ШІ|verified examples|AI not connected/i));
  const controls={};
  async function trial(selector){const l=p.locator(selector);await l.scrollIntoViewIfNeeded();try{await l.click({trial:true,timeout:1800});controls[selector]='CLICKABLE'}catch(e){controls[selector]=await l.evaluate(el=>{const r=el.getBoundingClientRect(),top=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return 'BLOCKED_BY_'+(top?.id||top?.tagName||'UNKNOWN')})}}
  await trial('#askInlineQuestion');await trial('#askInlineSubmit');await trial('#askInline .ask-example:first-of-type');
  await p.locator('#askInlineQuestion').fill(lang==='uk'?'Скільки тривог у Києві минулого місяця?':'How many alerts in Kyiv last month?');
  assert.ok((await p.locator('#askInlineQuestion').inputValue()).length>20);
  // A real user click/keyboard check only. Never submit to AI in the audit.
  await p.locator('#askInline').scrollIntoViewIfNeeded();await p.screenshot({path:out+'/ask-'+lang+'.png'});
  await trial('#showTour');
  if(controls['#showTour']==='CLICKABLE')await p.locator('#showTour').click({timeout:3000});else{await p.locator('#showTour').focus();await p.keyboard.press('Enter')}
  await p.locator('#introTour').waitFor({state:'visible'});
  await trial('#tourNext');
  if(controls['#tourNext']==='CLICKABLE')await p.locator('#tourNext').click({timeout:3000});else{await p.locator('#tourNext').focus();await p.keyboard.press('Enter')}
  await p.locator('#askInline.tour-target').waitFor({state:'visible'});
  assert.equal(await p.locator('#tourTitle').innerText(),lang==='uk'?'Запитати дані':'Ask the data');
  assert.ok(!(await p.locator('#tourText').innerText()).match(/тестовій версії|підключення ШІ|in this preview|when AI is connected/i));
  await p.screenshot({path:out+'/tour-'+lang+'.png'});
  const row={lang,viewport:[width,height],cities:23,panel:'PASS',tourKeyboardOrClick:'PASS',controls,errors};
  results.push(row);console.log('ASK_LIVE_UX_RESULT',JSON.stringify(row));await p.close();
 }
 // Compare previous immutable deploy to current immutable deploy for the
 // static archive, independent of the live question data from Git.
 const crypto=await import('node:crypto'),archive=[];
 for(const file of ['historical-daily-kpi.json','sitemap.xml','static-archive-manifest.json','stats/air-alerts-monthly.csv','stats/air-alerts-daily.csv']){
  const rows=[];
  for(const [label,url] of [['previous',old],['current',newDeploy]]){try{const r=await fetch(url+file,{signal:AbortSignal.timeout(20000)});assert.equal(r.status,200);const bytes=Buffer.from(await r.arrayBuffer());let meta={};if(file.endsWith('.json')){const j=JSON.parse(bytes);meta=file.startsWith('historical')?{generatedAt:j.meta?.generated_at,verifiedCities:j.meta?.verified_count}:{source:j.source_git_blob,months:j.verified_full_months}}
   rows.push({label,sha256:crypto.createHash('sha256').update(bytes).digest('hex'),...meta})}catch(e){rows.push({label,error:e.name})}}
  const item={file,unchanged:rows.length===2&&!!rows[0].sha256&&rows[0].sha256===rows[1].sha256,rows};archive.push(item);console.log('ASK_ARCHIVE_PREVIOUS_COMPARE',JSON.stringify(item));
 }
 fs.writeFileSync(out+'/ux-and-archive.json',JSON.stringify({results,archive,realModelCalls:0},null,2));
}finally{await browser.close()}
