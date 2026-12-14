import assert from 'node:assert/strict';import fs from 'node:fs';import path from 'node:path';import http from 'node:http';import {chromium} from 'playwright';
const out=process.argv[2],root=path.join(out,'site');
const server=http.createServer((req,res)=>{const u=new URL(req.url,'http://localhost'),p=path.resolve(root,'.'+u.pathname+(u.pathname.endsWith('/')?'index.html':''));if(!p.startsWith(path.resolve(root)+path.sep)||!fs.existsSync(p)||!fs.statSync(p).isFile()){res.writeHead(404);res.end();return}const ext=path.extname(p);res.setHeader('Content-Type',({'.html':'text/html; charset=utf-8','.css':'text/css','.js':'text/javascript','.json':'application/json','.svg':'image/svg+xml','.png':'image/png'})[ext]||'application/octet-stream');fs.createReadStream(p).pipe(res)});
await new Promise(r=>server.listen(0,'127.0.0.1',r));const base='http://127.0.0.1:'+server.address().port;
const browser=await chromium.launch({headless:true});let checks=0;const failures=[];const results=[];
fs.mkdirSync(path.join(out,'screenshots'),{recursive:true});
function ok(v,message){assert.ok(v,message);checks++}function eq(v,w){assert.equal(v,w);checks++}
try{
for(const [width,height,tag] of [[1440,1000,'desktop'],[390,844,'mobile']]){
 const page=await browser.newPage({viewport:{width,height},deviceScaleFactor:1});
 page.on('pageerror',e=>failures.push(String(e)));
 // Real homepage markup and link. Avoid network calls from the existing dashboard.
 await page.route('**/*',route=>route.request().url().startsWith(base)?route.continue():route.abort());
 for(const lang of ['uk','en']){
 const uk=lang==='uk',url=base+(uk?'/ask/':'/en/ask/');
 await page.goto(url);eq(await page.locator('html').getAttribute('lang'),lang);
 ok(await page.locator('#headerBrandLogo').evaluate(e=>e.complete&&e.naturalWidth>0),'production logo');
 eq(await page.locator('h1').count(),1);ok(await page.locator('h1').isVisible());
 eq(await page.locator('#builder,#manualPanel,#calculate').count(),0);
 eq(await page.locator('#answerPanel').isVisible(),false);
 ok(await page.locator('#previewNote').isVisible(),'honest preview indication');
 eq(await page.locator('#examples button').count(),4);
 eq(await page.locator('#langUk').getAttribute('aria-pressed'),String(uk));
 eq(await page.locator('#langEn').getAttribute('aria-pressed'),String(!uk));
 ok(!await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),'no horizontal overflow');
 const q=uk?'Скільки повітряних тривог почалося в Києві у жовтні 2026 року?':'How many alerts began in Odesa in September 2026?';
 await page.locator('#question').fill(q);await page.locator('#askButton').click();
 ok(await page.locator('#answerPanel').isVisible());ok((await page.locator('#answerText').innerText()).includes(uk?'224 повітряні тривоги':'Odesa'),'actual data');
 eq(await page.locator('#answerCards .kpi-card').count(),2);ok((await page.locator('#source').innerText()).includes(uk?'14 грудня 2026 року':'14 December 2026'));
 await page.screenshot({path:path.join(out,'screenshots',tag+'-'+lang+'.png'),fullPage:true});
 await page.locator('#question').fill('unrecognized brand new wording');await page.locator('#askButton').click();eq(await page.locator('#answerPanel').isVisible(),false);ok((await page.locator('#status').innerText()).includes(uk?'готові приклади':'saved examples'));
 await page.locator('#examples button').nth(1).click();ok(await page.locator('#answerPanel').isVisible());ok((await page.locator('#answerText').innerText()).length>40);
 await page.locator('.ask-method summary').click();ok(await page.locator('#interpretation').isVisible());ok((await page.locator('#interpretation').innerText()).length>5);
 await page.locator(uk?'#langEn':'#langUk').click();eq(await page.locator('html').getAttribute('lang'),uk?'en':'uk');
 results.push({viewport:tag,language:lang,status:'PASS'});
 }
 await page.close();
}
const page=await browser.newPage();await page.goto('file://'+path.join(out,'standalone','ask-data-uk.html'));await page.locator('#examples button').first().click();ok(await page.locator('#answerPanel').isVisible());await page.locator('#langEn').click();eq(await page.locator('html').getAttribute('lang'),'en');await page.close();
for(const lang of ['uk','en']){const f=fs.readFileSync(path.join(root,lang==='uk'?'index.html':'en/index.html'),'utf8');ok(f.includes('id="askDataLink"'));ok(f.includes('src="app.js?'));ok(f.includes('href="styles.css?'));const c=fs.readFileSync(path.join(out,'candidate',lang==='uk'?'ask/index.html':'en/ask/index.html'),'utf8');ok(c.includes('"mode":"disabled"'));ok(!c.includes('"actual":'));ok(!c.includes('"index":{'))}
assert.deepEqual(failures,[]);checks++;
fs.writeFileSync(path.join(out,'proof.json'),JSON.stringify({status:'PASS',checks,source:'32db3eacac791c0dff3ad53170b613552e45dda3',viewports:results,modelCalls:0,publicDeployment:false},null,2)+'\n');console.log('SITE_ASK_BROWSER_PASS '+checks);
}finally{await browser.close();await new Promise(r=>server.close(r))}
