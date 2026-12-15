import fs from 'node:fs';import assert from 'node:assert/strict';import {MODEL,modelInput,parseModelOutput} from './interpreter.mjs';
const account=process.env.CLOUDFLARE_ACCOUNT_ID?.trim(),token=process.env.CLOUDFLARE_API_TOKEN?.trim(),date='2026-12-15';assert.ok(/^[a-f0-9]{32}$/i.test(account||'')&&token);
const cases=[
 ['Коли у Києві був передостанній день без тривог?',{op:'last_clear_day',city:'kyiv',ordinal:2}],
 ['When was the second-to-last alert-free day in Kyiv?',{op:'last_clear_day',city:'kyiv',ordinal:2}],
 ['Коли був третій з кінця день без тривог у Києві?',{op:'last_clear_day',city:'kyiv',ordinal:3}],
 ['When were the penultimate alert-free weekends in Kyiv?',{op:'last_clear_weekend',city:'kyiv',ordinal:2}],
 ['Коли у Києві востаннє був день без тривог?',{op:'last_clear_day',city:'kyiv'}],
 ['Коли був 4-й з кінця день без тривог у Дніпрі?',{op:'last_clear_day',city:'dnipro',ordinal:4}],
 ['Коли був перший день без тривог у Києві?',{op:'unsupported'}],
 ['Скільки повітряних тривог почалося в Києві у грудні 2026 року?',{op:'total',city:'kyiv',metric:'count',from:'2026-12-01',to:'2026-12-14'}],
 ['Найдовша тривога в Києві з початку спостережень?',{op:'longest_alert',city:'kyiv'}]
];const rows=[];
try{for(const [q,expected] of cases){
 const response=await fetch('https://api.cloudflare.com/client/v4/accounts/'+account+'/ai/run/'+MODEL,{method:'POST',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},body:JSON.stringify(modelInput(q,date)),signal:AbortSignal.timeout(30000)});
 assert.equal(response.status,200);const j=await response.json();assert.notEqual(j.success,false);const plan=parseModelOutput(j.result??j,q,date);if(expected.ordinal===undefined&&expected.op.startsWith('last_clear')&&plan.ordinal===1)delete plan.ordinal;
 rows.push({question:q,plan,expected});assert.deepEqual(plan,expected);console.log('ASK_CLEAR_ORDINAL_MODEL_PASS',JSON.stringify(plan))
}
fs.writeFileSync(process.argv[2],JSON.stringify({status:'PASS',calls:rows.length,rows},null,2));console.log('ASK_CLEAR_ORDINAL_MODEL_PASS_ALL',rows.length);
}catch(e){fs.writeFileSync(process.argv[2],JSON.stringify({status:'FAIL',rows,error:e.message},null,2));throw e}
