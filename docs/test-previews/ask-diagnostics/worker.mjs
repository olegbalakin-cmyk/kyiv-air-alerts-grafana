import { MODEL, modelInput, parseModelOutput } from './interpreter.mjs';
import {kyivDate} from './core.mjs';
import {recordInference,saveReport,saveFeedback,purge} from './journal.mjs';
import {REQUEST_ID,newRequestId,beginAttempt,awaitStart,finishAttempt,purgeAttempts,boundedModel} from './attempts.mjs';
export default {async scheduled(event,env,ctx){ctx.waitUntil(Promise.all([purge(env,event.scheduledTime),purgeAttempts(env,event.scheduledTime)]));},async fetch(request,env,ctx){
 const origin=request.headers.get('Origin'), allowed=env.ALLOWED_ORIGIN;
 const headers={'Content-Type':'application/json','Cache-Control':'no-store','Vary':'Origin'};
 if(origin&&origin===allowed){headers['Access-Control-Allow-Origin']=origin;headers['Access-Control-Allow-Methods']='POST, OPTIONS';headers['Access-Control-Allow-Headers']='Content-Type'}
 let requestId=null,started=null,finished=false;
 const reply=(body,status=200)=>new Response(JSON.stringify(requestId?{...body,requestId}:body),{status,headers});
 if(!allowed||origin!==allowed)return reply({error:'origin'},403);
 if(request.method==='OPTIONS')return new Response(null,{status:204,headers});
 const path=new URL(request.url).pathname;
 if(request.method!=='POST'||!['/interpret','/report','/feedback'].includes(path))return reply({error:'method'},405);
 if(path==='/interpret'&&(!env.AI||!env.ASK_RATE||!env.TURNSTILE_SECRET||!env.TURNSTILE_HOSTNAME))return reply({error:'not_configured'},503);
 if(path!=='/interpret'&&(!env.ASK_JOURNAL||!env.ASK_LOG_RATE))return reply({error:'not_configured'},503);
 try{
  if(!request.headers.get('Content-Type')?.startsWith('application/json'))return reply({error:'content_type'},415);
  const reader=request.body?.getReader();if(!reader)return reply({error:'body'},400);let length=0,parts=[];while(true){const r=await reader.read();if(r.done)break;length+=r.value.byteLength;if(length>(path==='/report'?52000:6000)){await reader.cancel();return reply({error:'too_long'},413)}parts.push(r.value)}const bytes=new Uint8Array(length);let at=0;for(const p of parts){bytes.set(p,at);at+=p.length}
  const b=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes));
  if(path!=='/interpret'){
   const ip=request.headers.get('CF-Connecting-IP');if(!ip)return reply({error:'identity'},403);
   if(!(await env.ASK_LOG_RATE.limit({key:ip})).success)return reply({error:'rate_limit'},429);
   const ok=await (path==='/report'?saveReport:saveFeedback)(env,ctx,b);
   return ok?reply({saved:true}):reply({saved:false},409);
  }
  if(!b||typeof b!=='object'||Array.isArray(b)||!['notice,question,token','notice,question,requestId,token'].includes(Object.keys(b).sort().join(','))||(b.requestId!==undefined&&(typeof b.requestId!=='string'||!REQUEST_ID.test(b.requestId)))||b.notice!=='journal-v1'||typeof b.question!=='string'||b.question.trim().length<3||b.question.length>500||typeof b.token!=='string'||!b.token.trim()||b.token.length>2048)return reply({error:'invalid_question'},400);
  requestId=b.requestId??newRequestId();
  const ip=request.headers.get('CF-Connecting-IP');if(!ip)return reply({error:'identity'},403);
  const limit=await env.ASK_RATE.limit({key:ip});if(!limit.success)return reply({error:'rate_limit'},429);
  let check;try{check=await fetch('https://challenges.cloudflare.com/turnstile/v0/siteverify',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({secret:env.TURNSTILE_SECRET,response:b.token,remoteip:ip}),signal:AbortSignal.timeout(8000)});}catch{return reply({error:'challenge_unavailable'},503)}
  if(!check.ok)return reply({error:'challenge_unavailable'},503);
  let verified;try{verified=await check.json()}catch{return reply({error:'challenge_unavailable'},503)};if(!verified.success||verified.hostname!==env.TURNSTILE_HOSTNAME||verified.action!=='ask_data')return reply({error:'challenge'},403);
  // Journal a verified, rate-admitted request before calling the model.
  started=beginAttempt(env,ctx,requestId,b.question);
  await awaitStart(started);
  const asOf=kyivDate(Date.now());
  let plan,status='planned';
  const inference=await boundedModel(()=>env.AI.run(MODEL,modelInput(b.question,asOf)));
  if(inference.error)status=inference.error;
  else{try{plan=parseModelOutput(inference.output,b.question,asOf);if(plan.op==='unsupported')status='unsupported'}catch{status='invalid_plan'}}
  let receipt=null;try{receipt=await recordInference(env,ctx,{question:b.question,model:MODEL,plan,status:status==='model_timeout'?'model_error':status})}catch{}
  const finalWrite=finishAttempt(env,ctx,started,requestId,status,receipt);
  finished=true;await awaitStart(finalWrite);
  if(status==='model_timeout')return reply({error:'model_timeout',receipt},504);
  if(status==='model_error'||status==='invalid_plan')return reply({error:status,receipt},503);
  return reply({plan,asOf,receipt});
 }catch(e){
  if(started&&!finished)finishAttempt(env,ctx,started,requestId,'server_error',null);
  return reply({error:'server_error'},503)
 }
}};