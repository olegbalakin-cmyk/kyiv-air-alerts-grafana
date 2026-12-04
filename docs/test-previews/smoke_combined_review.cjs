const {chromium}=require(process.env.PREVIEW_TOOLS+"/node_modules/playwright");
const fs=require("node:fs"), assert=require("node:assert/strict"), path=require("node:path");
(async()=>{
  const base="http://127.0.0.1:8123/kyiv-air-alerts-grafana/review-2026-12-04/";
  const proof=process.env.PREVIEW_PROOF;
  const report=JSON.parse(fs.readFileSync(path.join(proof,"duration-proof.json"),"utf8"));
  const browser=await chromium.launch({channel:"chrome",headless:true,args:["--no-sandbox"]});
  try{
    const page=await browser.newPage({viewport:{width:1440,height:1000}});
    const errors=[];
    page.on("pageerror", e=>errors.push(e.message));
    await page.goto(base+"?city=kyiv&burdenyear=2026",{waitUntil:"domcontentloaded"});
    await page.waitForFunction(()=>window.Chart?.getChart("heavyDaysChart")?.data?.labels?.length>0,{},{timeout:90000});
    assert.ok(await page.evaluate(()=>state.lastCityKpi?.complete));
    const set=async(id,value)=>page.evaluate(([id,value])=>{const e=document.getElementById(id);e.value=value;e.dispatchEvent(new Event("change",{bubbles:true}));},[id,value]);
    await set("burdenYear","2026");
    assert.match(await page.locator("#heavyDaysChart").evaluate(e=>e.closest(".chart-card").querySelector("h3").textContent),/діб/);
    await set("burdenMode","alerts");
    for(const key of ["kyiv","kharkiv","odesa","lviv"]){
      await set("citySelect",key);await set("burdenYear","2026");
      const got=await page.evaluate(()=>{const c=Chart.getChart("heavyDaysChart");return {labels:c.data.labels,bins:c.data.datasets.map(d=>d.dayCounts),pct:c.data.datasets.map(d=>d.data)}});
      for(let i=0;i<got.labels.length;i++){
        const expected=report.bins[key][got.labels[i]];
        assert.deepEqual(got.bins.map(d=>d[i]),expected||[null,null,null,null,null,null],key+" "+got.labels[i]);
        if(expected&&expected.reduce((a,b)=>a+b,0)>0) assert.ok(Math.abs(got.pct.reduce((s,d)=>s+d[i],0)-100)<1e-8);
      }
    }
    await set("citySelect","kyiv");
    await page.locator("#alertBurdenSection").screenshot({path:path.join(proof,"dashboard-uk-duration.png")});
    const en=await browser.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true,deviceScaleFactor:1});
    en.on("pageerror",e=>errors.push(e.message));
    await en.goto(base+"en/?city=kyiv&burdenyear=2026&burdenmode=alerts",{waitUntil:"domcontentloaded"});
    await en.waitForFunction(()=>window.Chart?.getChart("heavyDaysChart")?.data?.labels?.length>0,{},{timeout:90000});
    assert.equal(await en.locator("html").getAttribute("lang"),"en");
    assert.match(await en.locator("#heavyDaysChart").evaluate(e=>e.closest(".chart-card").querySelector("h3").textContent),/individual alert durations/);
    await en.locator("#alertBurdenSection").screenshot({path:path.join(proof,"dashboard-en-duration-mobile.png")});
    const seo=await browser.newPage();
    await seo.goto(base+"stats/kyiv/2026-08/");
    assert.match(await seo.locator("h1").textContent(),/Статистика повітряних тривог/);
    assert.ok(await seo.locator(".month-answer").isVisible());
    assert.match(await seo.locator('meta[name="robots"]').getAttribute("content"),/noindex/);
    await seo.goto(base+"stats/kyiv/");
    assert.ok(await seo.locator('tr[data-city-month="2026-08"]').count());
    assert.deepEqual(errors,[]);
    fs.writeFileSync(path.join(proof,"browser-proof.json"),JSON.stringify({status:"PASS",cities:["kyiv","kharkiv","odesa","lviv"],ua:true,en:true,seo:true,kpi:true},null,2)+"\n");
    console.log("COMBINED_REVIEW_BROWSER_PASS");
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exit(1);});
