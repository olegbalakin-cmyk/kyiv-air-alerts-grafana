import fs from 'node:fs';
import assert from 'node:assert/strict';
import {fromDashboard,execute,formatResult,validatePlan,resolveClarificationInput,makeClarificationContext} from './core.mjs';
import {parseModelOutput} from './interpreter.mjs';
const idx=fromDashboard(JSON.parse(fs.readFileSync(process.argv[2]))),date='2026-12-16';
const parse=q=>parseModelOutput({response:'{"op":"unsupported"}'},q,date);
const original='рекордний місяць в києві по тривогам';
const p=parse(original);
assert.deepEqual(p,{op:'record',city:'kyiv',metric:'both',unit:'month',direction:'max'});
for(const q of ['Рекордний місяць у Києві','Worst month in Kyiv','Найгірший місяць у Києві за весь час'])assert.deepEqual(parse(q),p);
assert.equal(parse('Найспокійніший тиждень у Львові').direction,'min');
assert.equal(parse('Найгірший рік у Дніпрі за тривалістю тривог').metric,'seconds');
assert.equal(parse('Коли у Києві було найбільше тривог?').metric,'count');
assert.equal(parse('Рекордний день у Києві за кількістю тривог').metric,'count');
assert.equal(parse('Рекордний місяць в Києві у 2025 році').to,'2025-12-31');
assert.equal(parse('Рекордний місяць у Києві у 2027 році').op,'unsupported');
assert.equal(parse('Який був найгірший день тижня у Києві?').op,'unsupported');
const q='Найспокійніший рік по тривогах';
assert.equal(parse(q).field,'city');
assert.equal(parse(resolveClarificationInput('Львів',makeClarificationContext(q,'city')).question).city,'lviv');
assert.throws(()=>validatePlan({...p,unit:'hour'}));
assert.throws(()=>validatePlan({...p,city:'bogus'}));
assert.throws(()=>validatePlan({...p,from:'2026-01-01'}));
let checks=0;
for(const [city,c] of Object.entries(idx.cities)){
 for(const unit of ['day','week','month','year']){
  const groups=new Map();
  for(let i=0;i<c.counts.length;i++){
   const d=new Date(Date.parse(c.start)+i*86400000);
   if(unit==='week')d.setUTCDate(d.getUTCDate()-(d.getUTCDay()+6)%7);
   const id=d.toISOString().slice(0,unit==='month'?7:unit==='year'?4:10);
   if(!groups.has(id))groups.set(id,{count:0,seconds:0,n:0});
   const g=groups.get(id);g.n++;g.count+=c.counts[i];g.seconds+=c.daily_total_alert_duration_seconds[i];
  }
  const eligible=[...groups].filter(([key,g])=>{
   const d=new Date(key),next=new Date(key);
   if(unit==='year')next.setUTCFullYear(d.getUTCFullYear()+1);
   else if(unit==='month')next.setUTCMonth(d.getUTCMonth()+1);
   else next.setUTCDate(d.getUTCDate()+(unit==='day'?1:7));
   return g.n===(next-d)/86400000;
  });
  for(const direction of ['min','max']){
   const result=execute(idx,{...p,unit,direction,city});
   assert.equal(result.windows,eligible.length);
   for(const r of result.records){
    const best=Math[direction](...eligible.map(x=>x[1][r.metric]));
    assert.equal(r.best,best);
    assert.deepEqual(r.dates.map(w=>w.from),eligible.filter(x=>x[1][r.metric]===best).map(([k])=>new Date(k).toISOString().slice(0,10)));
    checks++;
   }
   for(const l of ['uk','en'])assert.ok(formatResult(result,l,false).length>20);
  }
 }
}
const days=Array(60).fill(0),fake={...idx,cities:{kyiv:{start:'2024-01-01',end:'2024-02-29',counts:days,daily_total_alert_duration_seconds:days}}};
assert.equal(execute(fake,p).records[0].dates.length,2);
assert.equal(execute(fake,{...p,from:'2024-01-02',to:'2024-02-28'}).windows,0);
assert.equal(execute(fake,{...p,unit:'year'}).windows,0);
assert.equal(execute(fake,{...p,unit:'week'}).windows,8);
console.log('PASS',checks,formatResult(execute(idx,p),'uk',false));
