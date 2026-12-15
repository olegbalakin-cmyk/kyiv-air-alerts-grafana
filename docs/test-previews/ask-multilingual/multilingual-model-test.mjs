import fs from 'node:fs';import assert from 'node:assert/strict';
import {MODEL,modelInput,parseModelOutput} from './interpreter.mjs';
import {CASES,DATE} from './cases.mjs';
const account=process.env.CLOUDFLARE_ACCOUNT_ID?.trim(),token=process.env.CLOUDFLARE_API_TOKEN?.trim();
assert.ok(/^[a-f0-9]{32}$/i.test(account||'')&&token);
const rows=[];let calls=0;
try{
 for(const [lang,q,expected] of CASES){
  const res=await fetch('https://api.cloudflare.com/client/v4/accounts/'+account+'/ai/run/'+MODEL,{method:'POST',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},body:JSON.stringify(modelInput(q,DATE)),signal:AbortSignal.timeout(30000)});
  calls++;
  if(!res.ok)throw Error('MODEL_HTTP_'+res.status);
  const j=await res.json();assert.notEqual(j.success,false);
  const plan=parseModelOutput(j.result??j,q,DATE);
  rows.push({lang,question:q,plan,expected,status:JSON.stringify(plan)===JSON.stringify(expected)?'MATCH':'CHECK'});
  assert.deepEqual(plan,expected,'Unexpected plan for '+lang+' synthetic case');
  rows.at(-1).status='PASS';console.log('ASK_MULTILINGUAL_REAL_MODEL_PASS',lang,JSON.stringify(plan));
 }
 fs.writeFileSync(process.argv[2],JSON.stringify({status:'PASS',calls,rows},null,2));console.log('ASK_MULTILINGUAL_REAL_MODEL_PASS_ALL',calls);
}catch(e){fs.writeFileSync(process.argv[2],JSON.stringify({status:'FAIL',calls,rows,error:String(e.message).slice(0,200)},null,2));throw e}
