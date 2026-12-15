import fs from 'node:fs';import assert from 'node:assert/strict';
import {fromDashboard,execute,formatResult,clearOrdinalHint,guardClearOrdinal,normalizeQueryHints} from './core.mjs';
import {calendarPeriods,calendarPlanGuard,fitOpenPeriods} from './calendar.mjs';
import {modelInput,parseModelOutput} from './interpreter.mjs';
import {CASES,DATE} from './cases.mjs';
const idx=fromDashboard(JSON.parse(fs.readFileSync(process.argv[2],'utf8')));
let checks=0;const eq=(a,b)=>{assert.deepEqual(a,b);checks++},ok=(a,m)=>{assert.ok(a,m);checks++},reject=f=>{assert.throws(f);checks++};
const result=[];
for(const [lang,q,want] of CASES){
 const p=parseModelOutput({response:JSON.stringify(want)},q,DATE);eq(p,want);
 eq(modelInput(q,DATE).messages[1].content,q);
 eq(normalizeQueryHints(normalizeQueryHints(q)),normalizeQueryHints(q));
 const effective=fitOpenPeriods(p,q,DATE,idx);
 if(effective.to&&effective.to>idx.cities[effective.city].end){reject(()=>execute(idx,effective));eq(effective,p)}
 else {const a=execute(idx,effective);for(const locale of ['uk','en'])ok(formatResult(a,locale,false).length>20)}
 if(want.ordinal){
  eq(clearOrdinalHint(q),want.ordinal);
  eq(guardClearOrdinal({...want,ordinal:1},q),want);
  eq(guardClearOrdinal({...want,op:want.op==='last_clear_day'?'last_clear_weekend':'last_clear_day'},q),{op:'unsupported'});
  eq(parseModelOutput({response:JSON.stringify({...want,ordinal:1})},q,DATE),want);
 }else{
  const periods=calendarPeriods(q,DATE);eq(periods.length,1);eq(periods[0].period,{from:want.from,to:want.to});
  reject(()=>calendarPlanGuard({...want,from:'2026-10-01',to:'2026-10-31'},q,DATE));
 }
 result.push({lang,question:q,plan:p,status:'PASS'});
}
for(const q of ['Kiedy był pierwszy dzień bez alarmów lotniczych w Kijowie?','Kdy byl první den bez leteckého poplachu v Kyjevě?','Wann war der erste Tag ohne Luftalarm in Kiew?','Quand était le premier jour sans alerte aérienne à Kyiv ?','¿Cuándo fue el primer día sin alertas aéreas en Kiev?','Когда был первый день без воздушных тревог в Киеве?']){
 eq(clearOrdinalHint(q),0);eq(guardClearOrdinal({op:'last_clear_day',city:'kyiv'},q),{op:'unsupported'});
}
for(const q of ['Ile alarmów 4 grudnia 2026 w Kijowie?','Kolik poplachů 4. prosince 2026 v Kyjevě?','Wie viele Luftalarme am 4. Dezember 2026?','Combien d’alertes le 4 décembre 2026 ?','¿Cuántas alertas el 4 de diciembre de 2026?','Сколько тревог 4 декабря 2026 в Киеве?']){
 eq(calendarPeriods(q,DATE),[]);
 const p={op:'total',city:'kyiv',metric:'count',from:'2026-12-04',to:'2026-12-04'};eq(parseModelOutput({response:JSON.stringify(p)},q,DATE),p);
}
for(const q of ['Ile alarmów będzie jutro?','Kolik poplachů bude zítra?','Wie viele Luftalarme morgen?','Combien d’alertes demain ?','¿Cuántas alertas mañana?','Сколько тревог завтра?']){
 const p={op:'total',city:'kyiv',metric:'count',from:'2026-12-16',to:'2026-12-16'};
 eq(parseModelOutput({response:JSON.stringify(p)},q,DATE),{op:'unsupported'});
}
// Open calendar month clipping in the actual preview's Dec13 snapshot, but
// never silently clip a named historical day outside verified coverage.
for(const [lang,q,p] of CASES.filter(x=>x[2].from==='2026-12-01')){
 const small={cities:{kyiv:{end:'2026-12-13'}}};
 eq(fitOpenPeriods(p,q,DATE,small),{...p,to:'2026-12-13'});
}
fs.writeFileSync(process.argv[3],JSON.stringify({status:'PASS',checks,cases:result,languages:[...new Set(result.map(x=>x.lang))],actualModelCalls:0},null,2));
console.log('ASK_MULTILINGUAL_UNIT_PASS',checks,result.length,'prompts');
