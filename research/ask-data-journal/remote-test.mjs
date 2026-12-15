// Real D1 REST storage proof, synthetic rows only, no public worker or model.
import fs from 'node:fs';import assert from 'node:assert/strict';import {recordInference,saveReport,saveFeedback,purge,RETENTION,RECEIPT_TTL} from './journal.mjs';
const account=process.env.CLOUDFLARE_ACCOUNT_ID?.trim(),token=process.env.CLOUDFLARE_API_TOKEN?.trim();
assert.ok(/^[a-f0-9]{32}$/i.test(account||'')&&token,'credentials missing');
const apiBase='https://api.cloudflare.com/client/v4/accounts/'+account;
const name='air-alerts-ask-journal-test';
async function api(method,path,body,label){
 const r=await fetch(apiBase+path,{method,headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},...(body===undefined?{}:{body:JSON.stringify(body)}),signal:AbortSignal.timeout(20000)});
 let j;try{j=await r.json()}catch{throw Error(label+' HTTP '+r.status)}
 if(!r.ok||!j.success)throw Error(label+' HTTP '+r.status+' codes '+JSON.stringify((j.errors||[]).map(e=>e.code)));
 return j;
}
let billing='previous_owner_free_confirmation';
try{const sub=await api('GET','/subscriptions',undefined,'subscription read');assert.ok(!/workers[ _-]?(?:paid|unbound|bundled)/i.test(JSON.stringify(sub.result)),'Workers Paid detected');billing='no_explicit_paid_workers'}catch(e){if(!/subscription read HTTP (401|403|404)/.test(e.message))throw e}
const list=await api('GET','/d1/database?per_page=100',undefined,'D1 list');
assert.ok(Array.isArray(list.result)&&Number(list.result_info?.total_count??list.result.length)<=10,'free DB count gate');
let existing=list.result.filter(x=>x.name===name);assert.ok(existing.length<=1);
let created=false,item;
if(existing.length){item=existing[0];}else{
 assert.ok(list.result.length<10,'no free database slots');
 item=(await api('POST','/d1/database',{name,jurisdiction:'eu',read_replication:{mode:'disabled'}},'D1 create')).result;created=true;
}
const id=item.uuid;assert.match(id,/^[a-f0-9-]{36}$/i);
const details=(await api('GET','/d1/database/'+id,undefined,'D1 verify')).result;
assert.equal(details.name,name);assert.equal(details.jurisdiction,'eu');
console.log('ASK_D1_DATABASE_VERIFIED',name,'EU',created?'created':'existing');
async function query(sql,params=[]){
 const j=await api('POST','/d1/database/'+id+'/query',{sql,params},'D1 SQL');
 assert.ok(Array.isArray(j.result)&&j.result.length===1&&j.result[0].success===true,'D1 result mismatch');
 return j.result[0]
}
const tables=await query("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' AND name NOT LIKE '_cf_%'");
assert.ok(tables.results.every(x=>x.name==='ask_journal'),'unexpected tables: do not modify');
const schema=fs.readFileSync(new URL('./schema.sql',import.meta.url),'utf8').replace(/--[^\n]*/g,'').split(';').map(x=>x.trim()).filter(Boolean);
for(const s of schema)await query(s);
const initial=(await query('SELECT COUNT(*) AS n FROM ask_journal')).results[0].n;assert.equal(initial,0,'test database not empty; stop without touching existing records');
const env={ASK_JOURNAL:{prepare(sql){return {bind(...params){return {run:()=>query(sql,params)}}}}}};
let checks=0;const eq=(a,b)=>{assert.deepEqual(a,b);checks++};const ok=a=>{assert.ok(a);checks++};
const now=Date.now(),ctx={waitUntil(){}},plan={op:'total',city:'kyiv'},prefix='SYNTHETIC_D1_PROOF_20261215_';
const listRows=async()=> (await query('SELECT * FROM ask_journal ORDER BY created_at,question')).results;
const report=(receipt,status='answered',answer='Synthetic verified answer')=>({receipt,status,answer,release:'a'.repeat(64),generatedAt:'2026-12-15T10:00:00+02:00',language:'uk'});
// REST latency can exceed the production 600 ms best-effort deadline.
// Run identical SQL functions using a local timing adapter only; the
// native Worker binding and real timeouts are a separate integration gate.
const nativeTimeout=globalThis.setTimeout;
globalThis.setTimeout=(fn,ms,...a)=>nativeTimeout(fn,ms===600?15000:ms,...a);
try{
 const good=await recordInference(env,ctx,{question:prefix+'answered',model:'synthetic',plan,status:'planned',now});
 ok(/^[a-f0-9]{64}$/.test(good));eq(await saveReport(env,ctx,report(good),now+1),true);
 eq(await saveReport(env,ctx,report(good,'answered','duplicate'),now+2),false);
 eq(await saveFeedback(env,ctx,{receipt:good,vote:-1},now+3),true);
 eq(await saveFeedback(env,ctx,{receipt:good,vote:1},now+4),false);
 const no=await recordInference(env,ctx,{question:prefix+'unsupported',model:'synthetic',plan:{op:'unsupported'},status:'unsupported',now:now+5});
 ok(no);eq(await saveReport(env,ctx,report(no,'answered'),now+6),false);
 eq(await saveReport(env,ctx,report(no,'unsupported','Synthetic unsupported'),now+7),true);
 const err=await recordInference(env,ctx,{question:prefix+'error',model:'synthetic',status:'model_error',now:now+8});ok(err);
 eq(await saveReport(env,ctx,report(err,'service_error','Synthetic service error'),now+9),true);
 const secret=await recordInference(env,ctx,{question:prefix+'person@example.org',model:'synthetic',plan,status:'planned',now:now+10});ok(secret);
 eq(await saveReport(env,ctx,report(secret,'answered','Synthetic contact +380671234567'),now+11),true);
 const expired=await recordInference(env,ctx,{question:prefix+'expired',model:'synthetic',plan,status:'planned',now:now-RECEIPT_TTL-10});ok(expired);
 eq(await saveReport(env,ctx,report(expired),now),false);
 eq(await saveFeedback(env,ctx,{receipt:expired,vote:1},now),false);
 const old=await recordInference(env,ctx,{question:prefix+'old',model:'synthetic',plan,status:'planned',now:now-RETENTION-100});ok(old);
 await purge(env,now);
 const rows=await listRows();eq(rows.length,5);eq(rows.find(x=>x.question===prefix+'answered').answer,'Synthetic verified answer');eq(rows.find(x=>x.question===prefix+'answered').feedback,-1);
 eq(rows.find(x=>x.question===prefix+'unsupported').report_status,'unsupported');
 eq(rows.find(x=>x.question===prefix+'error').report_status,'service_error');
 eq(rows.filter(x=>x.redacted===1).length,1);ok(!JSON.stringify(rows).includes('example.org'));ok(!JSON.stringify(rows).includes('380671234567'));ok(!JSON.stringify(rows).includes(good));
 eq(rows.filter(x=>x.question===prefix+'old').length,0);
 const priority=await query("SELECT report_status,feedback FROM ask_journal WHERE feedback=-1 OR interpretation_status<>'planned' OR report_status IS NULL OR report_status<>'answered' ORDER BY created_at DESC LIMIT 10");
 eq(priority.results.length,4);
 console.log('ASK_REAL_D1_STORAGE_PASS',JSON.stringify({checks,rows:rows.length,prioritized:priority.results.length,realModelCalls:0,restTimingAdapter:true}));
 fs.mkdirSync(process.argv[2],{recursive:true});
 fs.writeFileSync(process.argv[2]+'/proof.json',JSON.stringify({status:'PASS',databaseName:name,jurisdiction:'eu',created,billing,checks,syntheticOnly:true,realModelCalls:0,workerBindingVerified:false,restTimingAdapter:true},null,2));
}finally{
 globalThis.setTimeout=nativeTimeout;
 // Isolated, initially empty DB; erase ONLY our synthetic entries and the
 // one known redacted fixture. Never delete any other database or table.
 await query("DELETE FROM ask_journal WHERE question LIKE ? OR (question=? AND model='synthetic')",[prefix+'%','[redacted: possible personal or sensitive data]']);
 const n=(await query('SELECT COUNT(*) AS n FROM ask_journal')).results[0].n;eq(n,0);console.log('ASK_D1_TEST_CLEANUP_PASS',n)
}
