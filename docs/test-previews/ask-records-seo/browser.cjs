const {chromium}=require('playwright'),assert=require('node:assert/strict'),fs=require('fs');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.PREVIEW_CHROME_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
 try{
 const base='http://127.0.0.1:8123/review-ask-2026-12-14/';
 const {parseModelOutput}=await import('./worker/interpreter.mjs');
 for(const width of [390,1440])for(const lang of ['uk','en']){
  const page=await browser.newPage({viewport:{width,height:900}}),errors=[];
  page.on('pageerror',e=>errors.push(String(e)));
  await page.addInitScript(()=>localStorage.setItem('air-alerts-intro-tour-v6','1'));
  const uk=lang==='uk',ep='https://mock.workers.dev',headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Methods':'POST, OPTIONS','Access-Control-Allow-Headers':'Content-Type'};
  let calls=0;
  await page.route('**/*',async r=>{
   const u=r.request().url();
   if(u.includes('ask-inline-config.json'))return r.fulfill({json:{mode:'live',endpoint:ep+'/interpret',siteKey:'0xLOCALMOCKTESTKEY123456789',dataUrl:'data.json',origin:new URL(base).origin}});
   if(u.startsWith('https://challenges.cloudflare.com/turnstile/v0/api.js'))return r.fulfill({contentType:'application/javascript',body:"window.turnstile={render:(el,o)=>{setTimeout(()=>o.callback('mock-token'),50);return 'mock'},remove:()=>{}};window.onAskInlineTurnstileLoaded();"});
   if(u.startsWith(ep)){
    if(r.request().method()==='OPTIONS')return r.fulfill({status:204,headers});
    if(!u.endsWith('/interpret'))return r.fulfill({json:{saved:true},headers});
    calls++;
    const b=r.request().postDataJSON(),plan=parseModelOutput({response:'{"op":"unsupported"}'},b.question,'2026-12-16');
    return r.fulfill({headers,json:{plan,asOf:'2026-12-16',requestId:b.requestId,receipt:'a'.repeat(64)}});
   }
   return u.startsWith('http://127.0.0.1:8123/')?r.continue():r.abort();
  });
  await page.goto(base+(uk?'':'en/'));
  await page.waitForFunction(()=>document.querySelector('#citySelect')?.options.length===23);
  const meta=await page.evaluate(()=>({lang:document.documentElement.lang,alt:document.querySelector('#headerBrandLogo').alt,desc:document.querySelector('meta[name=description]').content,og:document.querySelector('meta[property="og:description"]').content,schema:JSON.parse(document.querySelector('script[type="application/ld+json"]').textContent)['@graph'],overflow:document.documentElement.scrollWidth>innerWidth}));
  assert.equal(meta.lang,lang);assert.equal(meta.alt,uk?'Повітряні тривоги':'Air alerts');assert.equal(meta.desc,meta.og);assert.equal(meta.desc,meta.schema[1].description);assert.equal(meta.overflow,false);assert.deepEqual(meta.schema.map(x=>x['@type']),['WebSite','Dataset']);
  assert.equal(await page.getByRole('heading',{name:meta.alt,exact:true,level:1}).count(),1);
  async function ask(text,part){
   await page.fill('#askInlineQuestion',text);await page.click('#askInlineSubmit');
   await page.waitForFunction(t=>document.querySelector('#askInlineAnswer').innerText.includes(t),part,{timeout:5000});
  }
  await ask(uk?'рекордний місяць в києві по тривогам':'Worst month in Kyiv','224');
  assert.match(await page.innerText('#askInlineAnswer'),/242/);
  await page.locator('#askInline').screenshot({path:process.argv[2]+'/'+lang+width+'.png'});
  await ask(uk?'Найгірший місяць по тривогах':'Worst month for alerts',uk?'Для якого міста':'Which city');
  await ask(uk?'Київ':'Kyiv','224');
  assert.equal(calls,3);assert.deepEqual(errors,[]);console.log('BROWSER_PASS',lang,width,meta.desc.length);await page.close();
 }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
