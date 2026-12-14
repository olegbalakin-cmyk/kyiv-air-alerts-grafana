import fs from 'node:fs';import path from 'node:path';import assert from 'node:assert/strict';import {fromDashboard,validatePlan} from './core.mjs';
const [productionDir,dashboardPath,proofPath,outPath]=process.argv.slice(2);
const proof=JSON.parse(fs.readFileSync(proofPath,'utf8')), idx=fromDashboard(JSON.parse(fs.readFileSync(dashboardPath,'utf8')));
assert.equal(proof.runId,'49368455852');assert.equal(proof.head,'eb056aa24a9a527e6160f19c268c39b5ef7615f7');assert.equal(proof.sourceCommit,'32db3eacac791c0dff3ad53170b613552e45dda3');assert.equal(proof.release,idx.meta.release_manifest_sha256);assert.equal(proof.passed,60);assert.equal(proof.results.length,60);
const examples=proof.results.map(row=>{assert.equal(row.status,'PASS');assert.equal(row.exact,true);assert.equal(row.equivalent,true);return{id:row.id,question:row.question,actual:validatePlan(row.actual)}});
const compact={schema:idx.schema,meta:idx.meta,cities:Object.fromEntries(Object.entries(idx.cities).map(([k,c])=>[k,{status:c.status,source_type:c.source_type,start:c.start,end:c.end,counts:c.counts,daily_total_alert_duration_seconds:c.daily_total_alert_duration_seconds}]))};
const dir=new URL('./',import.meta.url),read=n=>fs.readFileSync(new URL(n,dir),'utf8'),asset=n=>fs.readFileSync(path.join(productionDir,n),'utf8');
const svg=n=>'data:image/svg+xml;base64,'+Buffer.from(asset(n)).toString('base64');
const bundle={config:{mode:'preview'},index:compact,examples,sourceCommit:proof.sourceCommit,modelRun:proof.runId};
const core=read('core.mjs').replace(/^export /gm,'');
const json=b=>JSON.stringify(b).replace(/</g,'\\u003c').replace(/\u2028/g,'\\u2028').replace(/\u2029/g,'\\u2029');
const template=read('site-ask.html'),css=asset('styles.css'),askCss=read('site-ask.css'),client=read('site-ask.js');
const origin='https://ukraine-air-alerts.netlify.app';
function render(lang,standalone=false,mode='preview'){
const en=lang==='en',base=en?'/en/':'/',sibling=en?'../ask/':'../en/ask/';
const publicBundle=mode==='live'?{config:{mode:'disabled',endpoint:'',siteKey:'',dataUrl:'https://raw.githubusercontent.com/olegbalakin-cmyk/kyiv-air-alerts-grafana/site-prod/kyiv-air-alerts-grafana/data/dashboard_data.json'},prompts:examples.filter(x=>en?!/[а-яіїєґ]/iu.test(x.question):/[а-яіїєґ]/iu.test(x.question)).slice(0,4).map(({question})=>({question}))}:bundle;
const fields={LANG:lang,TITLE:en?'Ask the data — Air raid alerts':'Запитати дані — Повітряні тривоги',DESCRIPTION:en?'Ask questions about historical air raid alert statistics.':'Запитання про історичну статистику повітряних тривог.',LANG_LABEL:en?'Language':'Мова',NAV_LABEL:en?'Navigation':'Навігація',BRAND_ALT:en?'Air raid alerts — cities of Ukraine':'Повітряні тривоги — міста України',HOME:standalone?origin+base:base,ARCHIVE:origin+base+'stats/',UK_URL:standalone?'ask-data-uk.html':'/ask/',EN_URL:standalone?'ask-data-en.html':'/en/ask/',BRAND:svg('brand-horizontal-'+lang+'-dark.svg'),ICON:svg('favicon.svg'),SITE_CSS:css,ASK_CSS:askCss,BUNDLE:json(publicBundle),CORE:core,CLIENT:client};
let h=template;for(const [k,v] of Object.entries(fields))h=h.replaceAll('__'+k+'__',()=>v);
if(standalone)h=h.replace('<script>'+core,'<script>'+core); // explicit self-contained file, no remote assets needed
assert.ok(!/__([A-Z_]{3,})__/.test(h));assert.ok(!h.includes('CLOUDFLARE_API_TOKEN'));assert.ok(!h.includes('manualPanel'));return h
}
fs.mkdirSync(path.join(outPath,'standalone'),{recursive:true});
for(const lang of ['uk','en']){
 const route=lang==='uk'?'ask':'en/ask';
 for(const [sub,mode] of [['site','preview'],['candidate','live']]){const p=path.join(outPath,sub,route);fs.mkdirSync(p,{recursive:true});fs.writeFileSync(path.join(p,'index.html'),render(lang,false,mode))}
 fs.writeFileSync(path.join(outPath,'standalone','ask-data-'+lang+'.html'),render(lang,true,'preview'));
}
// Build the real dashboard's navigation entry on top of the exact production HTML; do not modify any chart or data source.
for(const lang of ['uk','en']){
 const sub=lang==='uk'?'':'en',p=path.join(outPath,'site',sub,'index.html');
 const home=fs.readFileSync(p,'utf8'),marker='<div id="updatedAt" class="updated-at"></div>';
 assert.equal(home.split(marker).length,2);
 const link='<a class="ghost-button" id="askDataLink" href="'+(lang==='uk'?'/ask/':'/en/ask/')+'" style="text-decoration:none">'+(lang==='uk'?'Запитати дані':'Ask the data')+'</a>';
 fs.writeFileSync(p,home.replace(marker,marker+'\n      '+link));
}
console.log('SITE_ASK_BUILD_PASS '+JSON.stringify({examples:examples.length,source:bundle.sourceCommit,mode:'preview',candidate:'disabled'}));
