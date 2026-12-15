import fs from 'node:fs';import assert from 'node:assert/strict';import {fromDashboard,validatePlan,execute,formatResult} from './core.mjs';import {modelInput,parseModelOutput} from './interpreter.mjs';
const d=JSON.parse(fs.readFileSync(process.argv[2]+'/dashboard_data.json','utf8')),s=JSON.parse(fs.readFileSync(process.argv[2]+'/site_derived.json','utf8'));const idx=fromDashboard(d);
let checks=0;const eq=(a,b)=>{assert.deepEqual(a,b);checks++},ok=a=>{assert.ok(a);checks++};
const p={op:'longest_alert',city:'kyiv'},q='Найдовша тривога в Києві з початку спостережень?';
eq(validatePlan(p),p);eq(parseModelOutput({response:JSON.stringify(p)},q,'2026-12-15'),p);
assert.throws(()=>validatePlan({...p,from:'2026-01-01'}));checks++;
assert.throws(()=>validatePlan({...p,city:'all'}));checks++;
assert.throws(()=>execute(idx,p,{...s,meta:{...s.meta,publication_authority:{...s.meta.publication_authority,release_manifest_sha256:'x'}}}),/episode_source_unverified/);checks++;
assert.throws(()=>execute(idx,p,null),/episode_source_unverified/);checks++;
const k=execute(idx,p,s);eq(k.value,764.067);eq(k.months,['2026-09']);eq(k.uncertain,false);
ok(formatResult(k,'uk',false).includes('12 годин 44 хвилини'));ok(formatResult(k,'en',false).includes('12 hours 44 minutes'));
ok(formatResult(k,'uk',false).includes('вересні 2026 року'));
const cases=[];for(const city of Object.keys(idx.cities)){const x=execute(idx,{op:'longest_alert',city},s);ok(x.value===null||x.value>0);ok(x.months.every(m=>/^\d{4}-\d{2}$/.test(m)));ok(formatResult(x,'uk',false).length>100);ok(formatResult(x,'en',false).length>100);cases.push({city,status:x.uncertain?'COVERAGE_LIMIT':'PASS',months:x.months,value:x.value})}
const gap=structuredClone(s);gap.explorations.cities.kyiv.monthly=gap.explorations.cities.kyiv.monthly.filter(x=>x.month!=='2026-09');assert.throws(()=>execute(idx,p,gap),/episode_source_unverified/);checks++;
const corrupt=structuredClone(s);corrupt.explorations.cities.kyiv.monthly.find(x=>x.month==='2026-09').alerts_started++;assert.throws(()=>execute(idx,p,corrupt),/episode_source_unverified/);checks++;
const old=execute(idx,{op:'total',city:'kyiv',metric:'count',from:'2026-10-01',to:'2026-10-31'});eq(old.summary.count,224);
const daily=execute(idx,{op:'extreme_day',city:'kyiv',metric:'seconds',direction:'max',from:'2026-10-01',to:'2026-10-31'});ok(daily.dates.length>0&&daily.value>0);ok(modelInput(q,'2026-12-15').messages[0].content.includes('longest_alert'));
fs.writeFileSync(process.argv[3],JSON.stringify({status:'PASS',checks,cases,kyiv:{uk:formatResult(k,'uk',false),en:formatResult(k,'en',false)}},null,2));console.log('ASK_LONGEST_UNIT_PASS',checks,'cities',cases.length,'coverage limits',cases.filter(c=>c.status!=='PASS').length);
