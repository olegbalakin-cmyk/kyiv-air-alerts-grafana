// Private telemetry, no user identifier, IP, challenge token or raw error.
export const APP_VERSION='ask-journal-v1';
export const RETENTION=90*86400000;
export const RECEIPT_TTL=15*60000;
const HEX=/^[0-9a-f]{64}$/;
const OPS=new Set(['total','compare','rank','extreme_day','last_clear_day','last_clear_weekend','weekday_average','longest_alert','unsupported']);
const STATUS=new Set(['answered','unsupported','coverage_gap','data_error','render_error','service_error']);
const SECRET_PATTERN=/(?:[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}|(?:https?:\/\/|www\.)[^\s]+|(?<!\d)(?:\+?\d[\s().-]*){10,15}(?!\d)|\b(?:\d{1,3}\.){3}\d{1,3}\b|(?<![\p{L}\d])@[\p{L}\d_.-]+|\b(?:api[_ -]?key|password|passport|bearer|secret|iban)\b|(?:пароль|паспорт|ідентифікаційний код|мій номер|моя адреса|мене звати|моє ім[’']я|номер телефону))/iu;
export function sanitize(value,max){
 const s=typeof value==='string'?value.normalize('NFC').replace(/[\u0000-\u0008\u000b-\u001f\u007f]/g,'').trim():'';
 // Withhold the entire text when a sensitive pattern is detected. Not an
 // exhaustive PII detector; a prominent notice discourages personal data.
 return SECRET_PATTERN.test(s)?{text:'[redacted: possible personal or sensitive data]',redacted:1}:{text:s.slice(0,max),redacted:0};
}
async function hash(value){return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(value))),x=>x.toString(16).padStart(2,'0')).join('')}
function randomReceipt(){return Array.from(crypto.getRandomValues(new Uint8Array(32)),x=>x.toString(16).padStart(2,'0')).join('')}
async function bounded(promise,ctx,fallback=null){
 // Never wait indefinitely for D1. A slow write may finish in waitUntil;
 // do not give the client a capability unless its insertion was acknowledged.
 let timer;
 const work=promise.catch(()=>fallback);
 if(ctx?.waitUntil)ctx.waitUntil(work);
 try{return await Promise.race([work,new Promise(resolve=>{timer=setTimeout(()=>resolve(fallback),600)})])}
 finally{clearTimeout(timer)}
}
export async function recordInference(env,ctx,{question,model,plan,status,now=Date.now()}){
 if(!env.ASK_JOURNAL)return null;
 const receipt=randomReceipt(),clean=sanitize(question,500),operation=OPS.has(plan?.op)?plan.op:null;
 return bounded((async()=>{
  const key=await hash(receipt);
  const x=await env.ASK_JOURNAL.prepare('INSERT INTO ask_journal(receipt_hash,created_at,question,redacted,model,app_version,operation,interpretation_status) VALUES(?,?,?,?,?,?,?,?)').bind(key,now,clean.text,clean.redacted,model,APP_VERSION,operation,status).run();
  return x.success===true?receipt:null;
 })(),ctx);
}
export async function saveReport(env,ctx,b,now=Date.now()){
 if(!env.ASK_JOURNAL)return false;
 if(!b||Object.keys(b).sort().join(',')!=='answer,generatedAt,language,receipt,release,status'||typeof b.receipt!=='string'||!HEX.test(b.receipt)||!STATUS.has(b.status)||typeof b.answer!=='string'||b.answer.length>12000||!['uk','en'].includes(b.language)||!(b.release===null||typeof b.release==='string'&&HEX.test(b.release))||!(b.generatedAt===null||typeof b.generatedAt==='string'&&b.generatedAt.length<=40&&/^\d{4}-\d{2}-\d{2}T[0-9:.+-]+Z?$/.test(b.generatedAt)&&Number.isFinite(Date.parse(b.generatedAt))))return false;
 const a=sanitize(b.answer,12000);
 return bounded((async()=>{
  const key=await hash(b.receipt);
  const x=await env.ASK_JOURNAL.prepare("UPDATE ask_journal SET report_status=?,answer=?,redacted=max(redacted,?),data_release=?,data_generated_at=?,language=?,reported_at=? WHERE receipt_hash=? AND created_at>=? AND created_at<=? AND reported_at IS NULL AND ((interpretation_status='unsupported' AND ? IN ('unsupported','render_error','service_error')) OR (interpretation_status='planned' AND ? IN ('answered','coverage_gap','data_error','render_error','service_error')) OR (interpretation_status IN ('model_error','invalid_plan') AND ?='service_error'))").bind(b.status,a.text,a.redacted,b.release,b.generatedAt,b.language,now,key,now-RECEIPT_TTL,now,b.status,b.status,b.status).run();
  return x.success===true&&x.meta?.changes===1;
 })(),ctx,false);
}
export async function saveFeedback(env,ctx,b,now=Date.now()){
 if(!env.ASK_JOURNAL||!b||Object.keys(b).sort().join(',')!=='receipt,vote'||typeof b.receipt!=='string'||!HEX.test(b.receipt)||![-1,1].includes(b.vote))return false;
 return bounded((async()=>{
  const key=await hash(b.receipt);
  const x=await env.ASK_JOURNAL.prepare("UPDATE ask_journal SET feedback=?,feedback_at=? WHERE receipt_hash=? AND created_at>=? AND created_at<=? AND reported_at IS NOT NULL AND feedback IS NULL").bind(b.vote,now,key,now-RECEIPT_TTL,now).run();
  return x.success===true&&x.meta?.changes===1;
 })(),ctx,false);
}
export async function purge(env,now=Date.now()){
 if(!env.ASK_JOURNAL)return;
 // Bounded deletion; daily cron. Operator must monitor backlog/cron health.
 const d=await env.ASK_JOURNAL.prepare('DELETE FROM ask_journal WHERE receipt_hash IN (SELECT receipt_hash FROM ask_journal WHERE created_at<? ORDER BY created_at LIMIT 4000)').bind(now-RETENTION).run();
 if(d.success!==true)throw Error('purge_failed');
 const m=await env.ASK_JOURNAL.prepare('INSERT INTO ask_journal_maintenance(singleton,last_purge_at,deleted_rows,expired_remaining) VALUES(1,?,?,(SELECT COUNT(*) FROM ask_journal WHERE created_at<?)) ON CONFLICT(singleton) DO UPDATE SET last_purge_at=excluded.last_purge_at,deleted_rows=excluded.deleted_rows,expired_remaining=excluded.expired_remaining').bind(now,d.meta?.changes??0,now-RETENTION).run();
 if(m.success!==true)throw Error('maintenance_witness_failed');
}
