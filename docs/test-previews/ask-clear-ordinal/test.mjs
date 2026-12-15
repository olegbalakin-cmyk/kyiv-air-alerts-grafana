import fs from 'node:fs';import assert from 'node:assert/strict';import {fromDashboard,validatePlan,execute,formatResult,readableDate,clearOrdinalHint,guardClearOrdinal,dayNum,iso,CITIES} from './core.mjs';import {parseModelOutput} from './interpreter.mjs';
const idx=fromDashboard(JSON.parse(fs.readFileSync(process.argv[2],'utf8')));let checks=0;
const eq=(a,b)=>{assert.deepEqual(a,b);checks++};const ok=a=>{assert.ok(a);checks++};const reject=(fn)=>{assert.throws(fn);checks++};
const q='Коли у Києві був передостанній день без тривог?',p={op:'last_clear_day',city:'kyiv'};
for(const [text,n] of [[q,2],['Коли був третій з кінця день без тривог у Києві?',3],['Коли був 4-й з кінця день без тривог у Києві?',4],['Коли був 5 з кінця день без тривог?',5],['Передостанні вихідні без тривог у Києві',2],['Позапередостанній день без тривог',3],['When was the penultimate alert-free day in Kyiv?',2],['When was the second-to-last day without alerts in Kyiv?',2],['Third most recent alert-free weekend in Kyiv?',3],['4th most recent day without alerts in Kyiv?',4],['When was the last day without alerts in Kyiv?',null],['Коли у Києві востаннє був день без тривог?',null],['Перший день без тривог у Києві',0],['101-й з кінця день без тривог у Києві',0],['Два останні дні без тривог у Києві',0],['Коли був день без тривог у листопаді 2026 року?',null],['Скільки тривог було у другий день місяця?',null]])eq(clearOrdinalHint(text),n);
eq(guardClearOrdinal(p,q),{...p,ordinal:2});eq(guardClearOrdinal({...p,ordinal:3},q),{...p,ordinal:2});eq(guardClearOrdinal({op:'last_clear_weekend',city:'kyiv'},q),{op:'unsupported'});eq(guardClearOrdinal({...p,ordinal:3},'Коли востаннє був день без тривог?'),{op:'unsupported'});
eq(parseModelOutput({response:JSON.stringify(p)},q,'2026-12-15'),{...p,ordinal:2});
for(const n of [0,-1,1.5,101,'2',null])reject(()=>validatePlan({...p,ordinal:n}));reject(()=>validatePlan({op:'total',city:'kyiv',metric:'count',from:'2026-10-01',to:'2026-10-31',ordinal:2}));
const rowsFor=c=>c.counts.map((count,i)=>({date:iso(dayNum(c.start)+i),count,seconds:c.daily_total_alert_duration_seconds[i]}));
const expected={};
for(const city of Object.keys(CITIES)){const c=idx.cities[city],rows=rowsFor(c),clear=x=>x.count===0&&x.seconds===0;
 const days=rows.filter(clear).map(x=>[x.date]).reverse();
 const weekends=rows.flatMap((x,i)=>i>0&&new Date(x.date+'T00:00:00Z').getUTCDay()===0&&clear(x)&&clear(rows[i-1])?[[rows[i-1].date,x.date]]:[]).reverse();
 for(const [op,list] of [['last_clear_day',days],['last_clear_weekend',weekends]])for(const ordinal of [1,2,3,5,100]){
  const result=execute(idx,{op,city,ordinal});eq(result.dates,list[ordinal-1]??[]);eq(result.ordinal,ordinal);eq(result.matches,Math.min(ordinal,list.length));for(const lang of ['uk','en']){const text=formatResult(result,lang,false);ok(text.length>20);if(!result.dates.length&&ordinal>1)ok(text.includes(String(ordinal)))}
 }
 if(city==='kyiv')expected.kyiv={days:days.slice(0,5).map(x=>x[0]),weekends:weekends.slice(0,3)};
}
eq(expected.kyiv.days[0],'2026-12-13');ok(expected.kyiv.days[1]!==expected.kyiv.days[0]);
const second=execute(idx,{...p,ordinal:2});for(const lang of ['uk','en']){const answer=formatResult(second,lang,false);ok(answer.includes(readableDate(second.dates[0],lang)));ok(answer.includes(lang==='uk'?'Передостанній':'second-to-last'))}
const explicit=execute(idx,{...p,ordinal:2,from:'2026-12-13',to:'2026-12-13'});eq(explicit.dates,[]);eq(explicit.matches,1);ok(formatResult(explicit,'uk',false).includes('лише 1'));
const synthetic={meta:idx.meta,cities:{kyiv:{start:'2026-12-10',end:'2026-12-13',source_type:'exact_city',counts:[0,1,0,0],daily_total_alert_duration_seconds:[0,0,60,0]}}};
eq(execute(synthetic,{...p,ordinal:2}).dates,['2026-12-10']);eq(execute(synthetic,{...p,ordinal:3}).dates,[]);
fs.writeFileSync(process.argv[3],JSON.stringify({status:'PASS',checks,cities:23,expected,answerUK:formatResult(second,'uk',false),answerEN:formatResult(second,'en',false)},null,2));console.log('ASK_CLEAR_ORDINAL_UNIT_PASS',checks,JSON.stringify(expected.kyiv));console.log('ASK_CLEAR_ORDINAL_KYIV',formatResult(second,'uk',false).split('\n')[0]);
