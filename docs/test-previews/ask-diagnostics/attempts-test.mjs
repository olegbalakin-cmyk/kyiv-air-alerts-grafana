import fs from 'node:fs';import assert from 'node:assert/strict';import {DatabaseSync} from 'node:sqlite';import worker from './worker.mjs';
import {beginAttempt,finishAttempt,awaitStart,boundedModel,purgeAttempts,newRequestId} from './attempts.mjs';import {RETENTION} from './journal.mjs';
const db=new DatabaseSync(':memory:');db.exec(fs.readFileSync(new URL('./schema.sql',import.meta.url),'utf8'));
const binding={prepare(sql){return {bind(...args){return {async run(){const x=db.prepare(sql).run(...args);return {success:true,meta:{changes:Number(x.changes)}}}}}}}};
const rows=()=>db.prepare('SELECT * FROM ask_attempts ORDER BY rowid').all();
const origin='https://owner-preview.example',host='owner-preview.example',q='Коли був передостанній день в Києві без тривог?',plan={op:'last_clear_day',city:'kyiv',ordinal:2},waits=[],ctx={waitUntil:p=>waits.push(p)};
let checks=0,mode='ok',verify=true,rate=true,calls=0,current=null;
const eq=(a,b)=>{assert.deepEqual(a,b);checks++},ok=a=>{assert.ok(a);checks++};
const env={ASK_JOURNAL:binding,ASK_LOG_RATE:{limit:async()=>({success:true})},ALLOWED_ORIGIN:origin,TURNSTILE_HOSTNAME:host,TURNSTILE_SECRET:'private-test-secret',ASK_RATE:{limit:async()=>({success:rate})},AI:{run:async()=>{calls++;const r=rows().find(x=>x.request_id===current);eq(r.stage,'accepted');eq(r.finished_at,null);if(mode==='error')throw Error('private-error');return {response:mode==='invalid'?'bad JSON':JSON.stringify(mode==='unsupported'?{op:'unsupported'}:plan)}}}};
const realFetch=globalThis.fetch;globalThis.fetch=async()=>Response.json({success:verify,hostname:host,action:'ask_data'});
function post(question=q,id=newRequestId(),extra={},bindings=env){current=id;return worker.fetch(new Request('https://worker.example/interpret',{method:'POST',headers:{Origin:origin,'Content-Type':'application/json','CF-Connecting-IP':'192.0.2.1',...extra},body:JSON.stringify({notice:'journal-v1',question,requestId:id,token:'private-test-token'})}),bindings,ctx)}
try{
 eq((await post(q,newRequestId(),{Origin:'https://other.example'})).status,403);eq(rows().length,0);
 verify=false;eq((await post()).status,403);eq(rows().length,0);eq(calls,0);verify=true;
 rate=false;eq((await post()).status,429);eq(rows().length,0);rate=true;
 eq((await post(q,'bad')).status,400);eq(rows().length,0);
 const id=newRequestId();const res=await post(q,id);eq(res.status,200);const good=await res.json();eq(good.requestId,id);eq(good.plan,plan);eq(rows()[0].stage,'planned');ok(rows()[0].finished_at!==null);ok(/^[a-f0-9]{64}$/.test(rows()[0].receipt_hash));eq(rows()[0].question,q);ok(rows()[0].receipt_hash!==good.receipt);
 const j=db.prepare('SELECT interpretation_status FROM ask_journal WHERE receipt_hash=?').get(rows()[0].receipt_hash);eq(j.interpretation_status,'planned');
 mode='error';const failure=await post();eq(failure.status,503);eq((await failure.json()).error,'model_error');eq(rows().at(-1).stage,'model_error');
 mode='invalid';const invalid=await post();eq(invalid.status,503);eq((await invalid.json()).error,'invalid_plan');eq(rows().at(-1).stage,'invalid_plan');
 // Explicit ordinal guard can turn an incompatible model plan into unsupported.
 mode='unsupported';const no=await post('Is the moon made of cheese?');eq(no.status,200);eq((await no.json()).plan,{op:'unsupported'});eq(rows().at(-1).stage,'unsupported');
 mode='ok';await post('my email person@example.org');eq(rows().at(-1).redacted,1);ok(!rows().at(-1).question.includes('example.org'));
 const timeout=await boundedModel(()=>new Promise(()=>{}),10);eq(timeout,{error:'model_timeout'});
 eq(await boundedModel(()=>Promise.reject(Error('private-error')),10),{error:'model_error'});eq(await boundedModel(()=>42,10),{output:42});
 const pendingId=newRequestId();const pending=beginAttempt(env,ctx,pendingId,'interrupted');eq(await awaitStart(pending),true);eq(rows().at(-1).stage,'accepted');
 eq(await beginAttempt(env,ctx,pendingId,'duplicate'),false);eq(rows().at(-1).question,'interrupted');
 eq(await finishAttempt(env,ctx,pending,pendingId,'model_timeout',null),true);eq(rows().at(-1).stage,'model_timeout');
 const old=newRequestId();await beginAttempt(env,ctx,old,'expired',Date.now()-RETENTION-1000);await purgeAttempts(env);ok(!rows().some(x=>x.request_id===old));
 const broken={...env,ASK_JOURNAL:{prepare(){throw Error('private-db-error')}},AI:{run:async()=>({response:JSON.stringify(plan)})}};const degraded=await (await post(q,newRequestId(),{},broken)).json();eq(degraded.plan,plan);eq(degraded.receipt,null);
 await Promise.all(waits);
 for(const secret of ['192.0.2.1','private-test-token','private-test-secret','private-error',good.receipt])ok(!JSON.stringify(rows()).includes(secret));
 console.log('ASK_ATTEMPTS_SQLITE_PASS',JSON.stringify({checks,rows:rows().length,actualModelCalls:0}));
}finally{globalThis.fetch=realFetch;db.close()}
