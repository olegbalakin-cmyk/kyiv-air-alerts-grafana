import assert from 'node:assert/strict';import {chromium} from 'playwright';import {pathToFileURL} from 'node:url';import fs from 'node:fs';
const [file,output]=process.argv.slice(2),browser=await chromium.launch({headless:true}),url=pathToFileURL(file).href;
fs.mkdirSync(output,{recursive:true});let checks=0;const logs=[];
for(const [width,height,tag] of [[1280,900,'desktop'],[390,844,'mobile']]){
 const page=await browser.newPage({viewport:{width,height},deviceScaleFactor:1});
 page.on('pageerror',e=>logs.push(String(e)));const requests=[];page.on('request',r=>{if(/^https?:/.test(r.url()))requests.push(r.url())});
 await page.goto(url);await page.locator('#answer').waitFor();
 assert.match(await page.locator('#answer').innerText(),/224/);checks++;
 assert.match(await page.locator('#askStatus').innerText(),/Gemma 4/);checks++;
 assert.equal(await page.locator('#example option').count(),61);checks++;
 await page.locator('#example').selectOption('9');assert.match(await page.locator('#answer').innerText(),/Київ/);checks++;
 await page.locator('#example').selectOption('10');assert.match(await page.locator('#answer').innerText(),/Дніпро.*дані району/);checks++;
 await page.locator('#question').fill('Нове формулювання, якого немає у наборі?');await page.locator('#ask').click();assert.match(await page.locator('#answer').innerText(),/GitHub Actions/);checks++;
 assert.equal(await page.locator('#plan').innerText(),'');checks++;
 await page.locator('#op').selectOption('total');await page.locator('#city').selectOption('kyiv');await page.locator('#from').fill('2026-10-01');await page.locator('#to').fill('2026-10-31');await page.locator('#calculate').click();assert.match(await page.locator('#answer').innerText(),/224/);checks++;
 await page.locator('#city').selectOption('dnipro');await page.locator('#from').fill('2022-03-01');await page.locator('#to').fill('2022-03-02');await page.locator('#calculate').click();assert.match(await page.locator('#answer').innerText(),/Немає повного покриття/);checks++;
 await page.locator('#op').selectOption('rank');await page.locator('#city').selectOption('all');await page.locator('#from').fill('2026-10-01');await page.locator('#to').fill('2026-10-31');await page.locator('#calculate').click();assert.match(await page.locator('#answer').innerText(),/23\./);checks++;
 await page.locator('#language').click();assert.match(await page.locator('#heading').innerText(),/Ask about/);checks++;
 await page.locator('#example').selectOption('3');assert.match(await page.locator('#answer').innerText(),/Odesa.*district data/);checks++;
 assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);checks++;
 assert.equal(requests.length,0);checks++;
 await page.screenshot({path:output+'/'+tag+'-en.png',fullPage:true});
 await page.locator('#language').click();await page.locator('#example').selectOption('9');await page.screenshot({path:output+'/'+tag+'-uk.png',fullPage:true});checks++;
 await page.close();
}
assert.deepEqual(logs,[]);await browser.close();fs.writeFileSync(output+'/browser-proof.json',JSON.stringify({status:'PASS',checks,viewports:2,networkRequests:0,errors:logs},null,2)+'\n');console.log('BROWSER_PREVIEW_PASS '+checks+' assertions');