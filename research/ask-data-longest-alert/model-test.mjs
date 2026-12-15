import assert from 'node:assert/strict';import fs from 'node:fs';import {MODEL,modelInput,parseModelOutput} from './interpreter.mjs';import {fromDashboard,execute,formatResult} from './core.mjs';
const data=process.argv[2],out=process.argv[3],date='2026-12-15',idx=fromDashboard(JSON.parse(fs.readFileSync(data+'/dashboard_data.json','utf8'))),derived=JSON.parse(fs.readFileSync(data+'/site_derived.json','utf8'));
const account=process.env.CLOUDFLARE_ACCOUNT_ID?.trim(),token=process.env.CLOUDFLARE_API_TOKEN?.trim();assert.ok(/^[a-f0-9]{32}$/i.test(account||'')&&token);
const cases=[
 ['Найдовша тривога в Києві з початку спостережень?',{op:'longest_alert',city:'kyiv'}],
 ['What was the longest single alert in Kyiv ever?',{op:'longest_alert',city:'kyiv'}],
 ['Скільки повітряних тривог почалося в Києві у грудні 2026 року?',{op:'total',city:'kyiv',metric:'count',from:'2026-12-01',to:'2026-12-14'}],
 ['On which day in October 2026 did Kyiv spend the most total time under alert?',{op:'extreme_day',city:'kyiv',metric:'seconds',direction:'max',from:'2026-10-01',to:'2026-10-31'}],
 ['Найдовша тривога в Києві завтра?',{op:'unsupported'}],
 ['Longest single alert in Kyiv in October 2026?',{op:'unsupported'}]
];
const rows=[];try{for(const [q,expected] of cases){
 const response=await fetch('https://api.cloudflare.com/client/v4/accounts/'+account+'/ai/run/'+MODEL,{method:'POST',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},body:JSON.stringify(modelInput(q,date)),signal:AbortSignal.timeout(30000)});
 assert.equal(response.status,200);const j=await response.json();assert.notEqual(j.success,false);const plan=parseModelOutput(j.result??j,q,date);rows.push({question:q,plan,expected});assert.deepEqual(plan,expected);console.log('ASK_LONGEST_MODEL_PASS',JSON.stringify(plan));
}
fs.writeFileSync(out,JSON.stringify({status:'PASS',calls:rows.length,rows},null,2));console.log('ASK_LONGEST_REAL_MODEL_PASS',rows.length);
}catch(e){fs.writeFileSync(out,JSON.stringify({status:'FAIL',rows,error:e.message},null,2));throw e}
