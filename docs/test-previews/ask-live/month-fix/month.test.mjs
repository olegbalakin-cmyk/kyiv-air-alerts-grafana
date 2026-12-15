import assert from 'node:assert/strict';import fs from 'node:fs';import {calendarPeriods,calendarPlanGuard,fitOpenPeriods} from './calendar.mjs';import {fromDashboard,execute,formatResult} from './core.mjs';import {modelInput,parseModelOutput} from './interpreter.mjs';
const date='2026-12-15',q='Скільки повітряних тривог почалося в Києві у грудні 2026 року?',en='How many alerts began in Kyiv in December 2026?',p={op:'total',city:'kyiv',metric:'count',from:'2026-12-01',to:'2026-12-14'};
let checks=0;const eq=(a,b)=>{assert.deepEqual(a,b);checks++};const ok=a=>{assert.ok(a);checks++};
for(const text of [q,en,'Час під тривогою в Одесі за грудень 2026','How many alerts in Kyiv this month?','Скільки тривог цього місяця?'])eq(calendarPeriods(text,date).map(x=>x.period),[{from:p.from,to:p.to}]);
for(const [m,uk] of [[1,'січні'],[2,'лютому'],[3,'березні'],[4,'квітні'],[5,'травні'],[6,'червні'],[7,'липні'],[8,'серпні'],[9,'вересні'],[10,'жовтні'],[11,'листопаді'],[12,'грудні']]){const mm=String(m).padStart(2,'0');eq(calendarPeriods('Скільки тривог у Києві у '+uk+' 2026 року?', '2026-'+mm+'-15').map(x=>x.period),[{from:'2026-'+mm+'-01',to:'2026-'+mm+'-14'}])}
for(const text of ['How many alerts in Kyiv on December 14, 2026?','Скільки тривог 14 грудня 2026 року в Києві?','Скільки тривог 1–14 грудня 2026 року?','How many alerts in Kyiv in November 2026?','How many alerts will start in Kyiv in December 2026?','Скільки тривог буде у Києві у грудні 2026 року?','How many alerts in Kyiv on 2026-12-20 in December 2026?'])assert.deepEqual(calendarPeriods(text,date),[],text);checks++;
eq(calendarPeriods(q,'2026-12-01')[0].period,null);
eq(calendarPlanGuard(p,q,date),p);assert.throws(()=>calendarPlanGuard({...p,to:'2026-12-31'},q,date),/relative_date_mismatch/);checks++;
const idx=fromDashboard(JSON.parse(fs.readFileSync(process.argv[2],'utf8')));const effective=fitOpenPeriods(p,q,date,idx);
eq(effective.from,p.from);eq(effective.to,idx.cities.kyiv.end);ok(effective.to<p.to);
const out=execute(idx,effective);ok(out.summary.count>=0);ok(formatResult(out,'uk').includes('грудня'));
eq(fitOpenPeriods(p,'How many alerts from December 1 to December 14, 2026?',date,idx),p);
const shared={...p,op:'compare',other_city:'odesa',other_from:p.from,other_to:p.to};const fitted=fitOpenPeriods(shared,'Compare Kyiv and Odesa in December 2026',date,idx);eq(fitted.to,fitted.other_to);eq(fitted.to,[idx.cities.kyiv.end,idx.cities.odesa.end].sort()[0]);
ok(modelInput(q,date).messages[0].content.includes('named_current_month'));eq(parseModelOutput({response:JSON.stringify(p)},q,date),p);
console.log('ASK_CURRENT_MONTH_UNIT_PASS',JSON.stringify({checks,from:effective.from,to:effective.to,count:out.summary.count,answer:formatResult(out,'uk',false)}));
