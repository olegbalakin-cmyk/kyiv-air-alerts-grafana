import fs from 'node:fs';
import assert from 'node:assert/strict';
import {CITIES,fromDashboard,execute,formatResult,validatePlan,kyivDate} from './core.mjs';
import {parseModelOutput,modelInput} from './interpreter.mjs';
import {guardWeekdayRange,fitOpenPeriods} from './calendar.mjs';
import {planFailureCode} from './attempts.mjs';
const idx=fromDashboard(JSON.parse(fs.readFileSync(process.argv[2],'utf8'))),asOf='2026-12-15';
const base={op:'weekday_average',city:'kyiv',metric:'count'},dated={...base,from:'2026-10-01',to:'2026-10-31'};
let checks=0;const eq=(a,b)=>{assert.deepEqual(a,b);checks++},ok=(a,m)=>{assert.ok(a,m);checks++},reject=(f,m)=>{assert.throws(f,m);checks++};
const parse=(p,q)=>parseModelOutput({response:JSON.stringify(p)},q,asOf);
const queries=[
 ['uk','У який день тижня у Києві найбільше тривог?'],
 ['en','Which day of the week has the most alerts in Kyiv?'],
 ['pl','W który dzień tygodnia jest najwięcej alarmów w Kijowie?'],
 ['cs','Který den v týdnu je v Kyjevě nejvíce poplachů?'],
 ['de','An welchem Wochentag gibt es die meisten Luftalarme in Kiew?'],
 ['fr','Quel jour de la semaine compte le plus d’alertes à Kyiv ?'],
 ['es','¿Qué día de la semana tiene más alertas en Kiev?'],
 ['ru','В какой день недели в Киеве больше всего воздушных тревог?'],
 ['uk','У який день тижня у Києві найменше тривог за весь час?'],
 ['uk','У який день тижня у Києві найбільше з початку спостережень?']
];
for(const [lang,q] of queries){
 eq(parse(base,q),base);eq(parse(dated,q),base);eq(fitOpenPeriods(base,q,asOf,idx),base);
 eq(modelInput(q,asOf).messages[1].content,q);
}
const explicit=[
 'У який день тижня у Києві найбільше тривог у жовтні 2026 року?',
 'Which day of the week had most alerts in Kyiv in October 2026?',
 'У який день тижня у Києві найбільше тривог за минулий місяць?',
 'Which weekday had most alerts in Kyiv last month?',
 'Which day of the week had most alerts in Kyiv after the invasion?',
 'У який день тижня було найбільше тривог у Києві після вторгнення?',
 'У який день тижня буде найбільше тривог у Києві завтра?',
 'Which day of the week will have the most alerts in Kyiv tomorrow?',
 'Quel jour de la semaine a connu le plus d’alertes à Kyiv en octobre 2026 ?',
 'В какой день недели было больше всего тревог в Киеве в октябре 2026 года?'
];
for(const q of explicit)reject(()=>parse(base,q),/weekday_period_required/);
eq(parse(dated,explicit[0]),dated);eq(parse(dated,explicit[1]),dated);
const nov={...base,from:'2026-11-01',to:'2026-11-30'};eq(parse(nov,explicit[2]),nov);eq(parse(nov,explicit[3]),nov);
reject(()=>parse(dated,explicit[3]),/relative_date_mismatch/);
eq(parse({...base,from:'2026-12-16',to:'2026-12-16'},explicit[7]),{op:'unsupported'});
reject(()=>parse(base,'Скільки тривог у Києві?'),/weekday_period_required/);
reject(()=>validatePlan({...base,from:'2026-10-01'}),/invalid_date/);
reject(()=>validatePlan({...base,to:'2026-10-31'}),/invalid_date/);
reject(()=>validatePlan({...base,from:null,to:null}),/invalid_date/);
reject(()=>validatePlan({op:'total',city:'kyiv',metric:'count'}),/invalid_date/);
reject(()=>validatePlan({op:'rank',city:'all',metric:'count',direction:'max'}),/invalid_date/);
eq(parse({op:'unsupported'},'У який день тижня найбільше тривог?'),{op:'unsupported'});
ok(formatResult({op:'unsupported'},'uk',false).includes('Уточніть місто'));
eq(planFailureCode(new SyntaxError('private raw string')),'json_syntax');
eq(planFailureCode(Error('invalid_date')),'invalid_date');
eq(planFailureCode(Error('weekday_period_required')),'weekday_period_required');
eq(planFailureCode(Error('arbitrary potentially sensitive detail')),'other_validation_error');
const witnesses=[];
for(const city of Object.keys(CITIES)){
 const c=idx.cities[city];
 for(const metric of ['count','seconds']){
  const p={op:'weekday_average',city,metric},out=execute(idx,p);
  eq(out.summary.from,c.start);eq(out.summary.to,c.end);eq(out.allHistory,true);
  ok(c.end<asOf,'current day must remain excluded');
  const sums=Array(7).fill(0),days=Array(7).fill(0),values=metric==='count'?c.counts:c.daily_total_alert_duration_seconds;
  for(let i=0;i<values.length;i++){const weekday=new Date(Date.parse(c.start+'T00:00:00Z')+i*86400000).getUTCDay();days[weekday]++;sums[weekday]+=values[i]}
  eq(out.groups,days.map((n,weekday)=>({weekday,days:n,value:n?sums[weekday]/n:null})));
  for(const lang of ['uk','en']){
   const text=formatResult(out,lang,false);
   ok(text.includes(lang==='uk'?'За всю доступну історію':'Across the full available history'));
   ok(text.includes(lang==='uk'?'Найнижчий середній показник':'Lowest average'));
   ok(text.length>100);
  }
  witnesses.push({city,metric,from:c.start,to:c.end,days:values.length,status:'PASS'});
 }
}
const explicitResult=execute(idx,dated);eq(explicitResult.allHistory,false);eq(explicitResult.summary.from,dated.from);eq(explicitResult.summary.to,dated.to);
ok(!formatResult(explicitResult,'uk',false).includes('За всю доступну історію'));
fs.writeFileSync(process.argv[3],JSON.stringify({status:'PASS',checks,cities:23,witnesses,syntheticPrompts:queries.length+explicit.length,realModelCalls:0},null,2));
console.log('ASK_WEEKDAY_HISTORY_UNIT_PASS',checks,'cities',23,'independent series',witnesses.length);
