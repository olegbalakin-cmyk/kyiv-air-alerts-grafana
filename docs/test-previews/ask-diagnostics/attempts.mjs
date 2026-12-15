import {sanitize,RETENTION} from './journal.mjs';
export const REQUEST_ID=/^[a-f0-9]{32}$/;
const STAGES=new Set(['planned','unsupported','model_error','model_timeout','invalid_plan','server_error']);
export function newRequestId(){return Array.from(crypto.getRandomValues(new Uint8Array(16)),b=>b.toString(16).padStart(2,'0')).join('')}
function retain(ctx,p){if(ctx?.waitUntil)ctx.waitUntil(p);return p}
export function beginAttempt(env,ctx,id,question,now=Date.now()){
 const work=(async()=>{
  if(!env.ASK_JOURNAL||!REQUEST_ID.test(id))return false;
  const q=sanitize(question,500);
  const x=await env.ASK_JOURNAL.prepare('INSERT INTO ask_attempts(request_id,created_at,question,redacted,stage) VALUES(?,?,?,?,?) ON CONFLICT(request_id) DO NOTHING').bind(id,now,q.text,q.redacted,'accepted').run();
  return x.success===true&&x.meta?.changes===1;
 })().catch(()=>false);
 return retain(ctx,work);
}
// Give storage a bounded head start before inference. A slow insert can finish in waitUntil.
export async function awaitStart(started,ms=600){
 let timer;
 try{return await Promise.race([started,new Promise(resolve=>{timer=setTimeout(()=>resolve(false),ms)})])}
 finally{clearTimeout(timer)}
}
export function finishAttempt(env,ctx,started,id,stage,receipt,now=Date.now()){
 const work=(async()=>{
  if(!STAGES.has(stage)||!await started)return false;
  const hash=typeof receipt==='string'&&/^[a-f0-9]{64}$/.test(receipt)?Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(receipt))),b=>b.toString(16).padStart(2,'0')).join(''):null;
  const x=await env.ASK_JOURNAL.prepare("UPDATE ask_attempts SET stage=?,finished_at=?,receipt_hash=? WHERE request_id=? AND stage='accepted'").bind(stage,now,hash,id).run();
  return x.success===true&&x.meta?.changes===1;
 })().catch(()=>false);
 return retain(ctx,work);
}
export async function purgeAttempts(env,now=Date.now()){
 if(!env.ASK_JOURNAL)return;
 const x=await env.ASK_JOURNAL.prepare('DELETE FROM ask_attempts WHERE request_id IN (SELECT request_id FROM ask_attempts WHERE created_at<? ORDER BY created_at LIMIT 4000)').bind(now-RETENTION).run();
 if(x.success!==true)throw Error('attempt_purge_failed');
}
// No retries and no raw model error exposure. Keep a handler on a late rejection.
export async function boundedModel(run,ms=18000){
 let timer;
 try{return await Promise.race([Promise.resolve().then(run).then(output=>({output}),()=>({error:'model_error'})),new Promise(resolve=>{timer=setTimeout(()=>resolve({error:'model_timeout'}),ms)})])}
 finally{clearTimeout(timer)}
}
