import fs from 'node:fs';
import assert from 'node:assert/strict';
import {CITIES,CLARIFICATION_FIELDS,detectedCities,validatePlan,makeClarificationContext,resolveClarificationInput,formatClarification,execute,fromDashboard,formatResult} from './core.mjs';
import {parseModelOutput} from './interpreter.mjs';
const DATE='2026-12-15', no={op:'unsupported'}, clarify=field=>({op:'clarify',field});
const total={op:'total',city:'kyiv',metric:'count',from:'2026-10-01',to:'2026-10-31'}, rank={op:'rank',city:'all',metric:'count',direction:'max',from:'2026-11-01',to:'2026-11-30'};
const compare={op:'compare',city:'kyiv',other_city:'lviv',metric:'count',from:'2026-11-01',to:'2026-11-30',other_from:'2026-11-01',other_to:'2026-11-30'};
const q='Скільки тривог було у жовтні 2026 року?', cmp='Порівняй Київ і Львів', period=cmp+'\n[Clarification: metric] за кількістю тривог';
export const CASES=[
 [q,total,clarify('city')],
 [q+'\n[Clarification: city] Київ',total,total],
 ['Де було найбільше тривог у листопаді?',no,rank],
 [cmp,compare,clarify('metric')],
 [period,compare,clarify('period')],
 [period+'\n[Clarification: period] минулий місяць',compare,compare],
 ['Порівняй Київ',no,clarify('other_city')],
 ['У який день тижня найбільше тривог?',no,clarify('city')],
 ['How many alerts in October 2026?',total,clarify('city')],
 ['How many alerts in Kyiv in October 2026?',total,total],
 ['Коли востаннє був день без тривог?',no,clarify('city')],
 ['What is the weather tomorrow?',no,no],
 ['Скільки тривог буде завтра?',clarify('city'),no],
 ['Скільки тривог у Києві завтра?',{...total,from:'2026-12-16',to:'2026-12-16'},no]
];
if(process.argv[2]){
 const idx=fromDashboard(JSON.parse(fs.readFileSync(process.argv[2],'utf8')));
 let checks=0;const eq=(a,b)=>{assert.deepEqual(a,b);checks++},ok=x=>{assert.ok(x);checks++};
 for(const [text,model,want] of CASES){const p=parseModelOutput({response:JSON.stringify(model)},text,DATE);eq(p,want);if(!['unsupported','clarify'].includes(p.op))for(const lang of ['uk','en'])ok(formatResult(execute(idx,p),lang,false).length>20)}
 for(const [key,labels] of Object.entries(CITIES))for(const label of labels)eq(detectedCities(label),[key]);
 for(const f of CLARIFICATION_FIELDS){eq(validatePlan(clarify(f)),clarify(f));for(const l of ['uk','en'])ok(formatClarification(f,l).length>10)}
 for(const malformed of [{op:'clarify',field:'other'},{op:'clarify',field:'city',city:'kyiv'},{op:'clarify'}]){assert.throws(()=>validatePlan(malformed));checks++}
 const now=1000,p=makeClarificationContext(q,'city',0,now);eq(resolveClarificationInput('Київ',p,now).question,q+'\n[Clarification: city] Київ');
 eq(resolveClarificationInput('Київ?',p,now).followup,true);
 eq(resolveClarificationInput('How many alerts in Lviv?',p,now).followup,false);
 eq(resolveClarificationInput('Київ',p,now+600000).followup,false);
 eq(makeClarificationContext(q,'city',3,now),null);
 eq(resolveClarificationInput('Київ',makeClarificationContext('x'.repeat(490),'city',0,now),now).tooLong,true);
 fs.writeFileSync(process.argv[3],JSON.stringify({status:'PASS',checks,cases:CASES.length,cityLabels:46},null,2));console.log('ASK_CONTEXT_UNIT_PASS',checks);
}
