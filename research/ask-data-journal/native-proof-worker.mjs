// Temporary, isolated native-D1 proof. No AI, no public reading, no real data.
// Removed from the account after proof; never shipped in the live Worker.
import {recordInference,saveReport,saveFeedback,RETENTION} from './journal.mjs';
import actual from './worker.mjs';
const origin='https://olegbalakin-cmyk.github.io';
export default {async fetch(req,env,ctx){
 const headers={'Content-Type':'application/json','Cache-Control':'no-store','Access-Control-Allow-Origin':origin,'Access-Control-Allow-Methods':'POST, OPTIONS','Access-Control-Allow-Headers':'Content-Type, Authorization','Vary':'Origin'};
 const reply=(body,status=200)=>Response.json(body,{status,headers});
 if(req.headers.get('Origin')!==origin)return reply({error:'origin'},403);
 if(req.method==='OPTIONS')return new Response(null,{status:204,headers});
 if(req.method!=='POST'||new URL(req.url).pathname!=='/proof'||!env.PROOF_TOKEN||req.headers.get('Authorization')!=='Bearer '+env.PROOF_TOKEN)return reply({error:'forbidden'},403);
 const db=env.ASK_JOURNAL,prefix='SYNTHETIC_NATIVE_JOURNAL_20261215_',model='synthetic-native-proof',now=Date.now(),checks=[];
 const check=(v,name)=>{if(!v)throw Error(name);checks.push(name)};
 const count=async()=>Number((await db.prepare('SELECT COUNT(*) AS n FROM ask_journal').first()).n);
 if(await count()!==0)return reply({error:'not_empty'},409);
 const report=(receipt,status='answered',answer='Synthetic displayed answer')=>({receipt,status,answer,release:'a'.repeat(64),generatedAt:'2026-12-15T10:00:00+02:00',language:'uk'});
 let success=false;
 try{
  const a=await recordInference(env,ctx,{question:prefix+'answered',model,plan:{op:'total'},status:'planned',now});
  check(!!a,'native insert');check(await saveReport(env,ctx,report(a),now+1),'native displayed answer');
  check(!await saveReport(env,ctx,report(a),now+2),'duplicate rejected');
  check(await saveFeedback(env,ctx,{receipt:a,vote:-1},now+3),'native negative feedback');
  check(!await saveFeedback(env,ctx,{receipt:a,vote:1},now+4),'duplicate feedback rejected');
  const n=await recordInference(env,ctx,{question:prefix+'unsupported',model,plan:{op:'unsupported'},status:'unsupported',now:now+5});
  check(!!n,'native unsupported insert');check(await saveReport(env,ctx,report(n,'unsupported','Synthetic unsupported'),now+6),'unsupported report');
  const x=await recordInference(env,ctx,{question:prefix+'error',model,status:'model_error',now:now+7});
  check(!!x,'native model error');check(await saveReport(env,ctx,report(x,'service_error','Synthetic error'),now+8),'native error report');
  const sensitive=await recordInference(env,ctx,{question:prefix+'person@example.org',model,plan:{op:'total'},status:'planned',now:now+9});
  check(!!sensitive,'native redaction');check(await saveReport(env,ctx,report(sensitive,'answered','Synthetic contact +380671234567'),now+10),'redacted report');
  const old=await recordInference(env,ctx,{question:prefix+'old',model,plan:{op:'total'},status:'planned',now:now-RETENTION-1000});check(!!old,'expired row inserted');
  const promises=[];await actual.scheduled({scheduledTime:now,cron:'17 3 * * *'},env,{waitUntil:p=>promises.push(p)});await Promise.all(promises);
  const maint=await db.prepare('SELECT * FROM ask_journal_maintenance WHERE singleton=1').first();
  check(maint.last_purge_at===now&&maint.deleted_rows===1&&maint.expired_remaining===0,'real binding scheduled handler deletion');
  const q=await db.prepare('SELECT question,answer,report_status,feedback,redacted FROM ask_journal ORDER BY created_at').all();const rows=q.results;
  check(rows.length===4,'row count');check(rows.some(v=>v.feedback===-1&&v.answer==='Synthetic displayed answer'),'actual feedback readback');
  check(rows.some(v=>v.report_status==='unsupported'),'actual unsupported readback');check(rows.some(v=>v.report_status==='service_error'),'actual error readback');
  check(rows.filter(v=>v.redacted===1).length===1&&!JSON.stringify(rows).includes('example.org')&&!JSON.stringify(rows).includes('380671234567'),'redaction readback');
  success=true;
 }catch(e){return reply({status:'FAIL',last:checks.at(-1)||'none'},500)}
 finally{
  await db.prepare('DELETE FROM ask_journal WHERE model=?').bind(model).run();
  await db.prepare('DELETE FROM ask_journal_maintenance WHERE singleton=1').run();
 }
 if(!success||await count()!==0)return reply({status:'FAIL',error:'cleanup'},500);
 return reply({status:'PASS',checks:checks.length,syntheticOnly:true,realModelCalls:0,scheduledHandler:'NATIVE_D1_SIMULATED_EVENT',empty:true});
}};
