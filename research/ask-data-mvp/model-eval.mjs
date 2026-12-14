import fs from 'node:fs';
import {MODEL,modelInput,parseModelOutput} from './interpreter.mjs';
import {validateIndex,fromDashboard,execute,formatResult} from './core.mjs';
import {performance} from 'node:perf_hooks';
const dir=new URL('./',import.meta.url), cases=JSON.parse(fs.readFileSync(new URL('model-cases.json',dir)));
const token=process.env.CLOUDFLARE_API_TOKEN?.trim(), account=process.env.CLOUDFLARE_ACCOUNT_ID?.trim();
if(process.env.GITHUB_REPOSITORY!=='olegbalakin-cmyk/kyiv-air-alerts-grafana'||process.env.GITHUB_REF!=='refs/heads/research/ask-data-mvp-20261214'||process.env.GITHUB_EVENT_NAME!=='push'||process.env.GITHUB_RUN_ATTEMPT!=='1'||!token||!(/^[a-f0-9]{32}$/i.test(account||'')))throw Error('guard rejected');
const idx=fromDashboard(JSON.parse(fs.readFileSync(process.argv[2],'utf8')));
const report={schema:'ask-data-model-proof-v1',model:MODEL,asOf:'2026-12-14',sourceCommit:'32db3eacac791c0dff3ad53170b613552e45dda3',sourceGenerated:idx.meta.generated_at,release:idx.meta.release_manifest_sha256,runId:process.env.GITHUB_RUN_ID,head:process.env.GITHUB_SHA,ownerConfirmedWorkersFree:true,results:[],calls:0};
const stable=o=>JSON.stringify(Object.fromEntries(Object.entries(o).sort(([a],[b])=>a.localeCompare(b))));
function outcome(p){try{return {result:execute(idx,p)}}catch(e){return {error:String(e.message)}}}
let stop=false;
async function one(c){
 if(stop)return;
 const t=performance.now(); report.calls++;
 const row={id:c.id,question:c.question,expected:c.expected,holdout:!!c.holdout};
 try{
  const res=await fetch('https://api.cloudflare.com/client/v4/accounts/'+account+'/ai/run/'+MODEL,{method:'POST',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},body:JSON.stringify(modelInput(c.question,report.asOf)),signal:AbortSignal.timeout(30000)});
  row.http=res.status;
  const body=await res.json();
  if(!res.ok||body.success===false){row.errorCodes=(body.errors||[]).map(e=>Number(e.code)).filter(Number.isFinite);row.status='API_ERROR';stop=true;return}
  const out=body.result??body;const usage=out.usage??body.usage??{};
  row.inputTokens=Number.isFinite(usage.prompt_tokens)?usage.prompt_tokens:null;
  row.outputTokens=Number.isFinite(usage.completion_tokens)?usage.completion_tokens:null;
  row.finish=out.choices?.[0]?.finish_reason??null;
  try{row.actual=parseModelOutput(out,c.question,report.asOf)}catch(e){row.status='INVALID_PLAN';row.parseError=String(e?.message||'unknown').slice(0,160);const raw=out?.choices?.[0]?.message?.content??out?.response;row.raw=typeof raw==='string'?raw.slice(0,800):null;return}
  const p=row.actual;row.exact=stable(p)===stable(c.expected);
  // Compare deterministic outputs, including coverage failures. Exact plan match is the primary measure.
  const got=outcome(p), want=outcome(c.expected);
  row.equivalent=JSON.stringify(got)===JSON.stringify(want);
  row.status=row.exact&&row.equivalent?'PASS':'MISMATCH';
  if(row.status==='PASS'&&got.error)row.coverageRejection=got.error;
  if(row.status==='PASS'&&got.result&&p.op==='last_clear_day')row.answer=formatResult(got.result);
 }catch(e){row.status='TRANSPORT_ERROR';row.kind=e?.name||'Error';stop=true}
 finally{row.latencyMs=Math.round(performance.now()-t);report.results.push(row);console.log(JSON.stringify({id:row.id,status:row.status,http:row.http??null,latencyMs:row.latencyMs,actual:row.actual??null,errorCodes:row.errorCodes??null}));}
}
await one(cases[0]); // prove API first before consuming further quota
if(!stop&&report.results[0]?.status!=='INVALID_PLAN'){
 let i=1;await Promise.all(Array.from({length:3},async()=>{while(!stop&&i<cases.length){const c=cases[i++];await one(c)}}));
}
report.results.sort((a,b)=>a.id-b.id);
report.passed=report.results.filter(x=>x.status==='PASS').length;
report.mismatches=report.results.filter(x=>x.status==='MISMATCH').length;
report.invalidPlans=report.results.filter(x=>x.status==='INVALID_PLAN').length;
report.usageComplete=report.results.length>0&&report.results.every(x=>Number.isFinite(x.inputTokens)&&Number.isFinite(x.outputTokens));
report.inputTokens=report.results.reduce((n,r)=>n+(r.inputTokens||0),0);report.outputTokens=report.results.reduce((n,r)=>n+(r.outputTokens||0),0);
report.estimatedNeurons=report.usageComplete?(report.inputTokens*0.10+report.outputTokens*0.30)/11:null;
report.summary={calls:report.calls,passed:report.passed,holdoutPassed:report.results.filter(x=>x.holdout&&x.status==='PASS').length,holdoutCases:cases.filter(x=>x.holdout).length,mismatches:report.mismatches,invalidPlans:report.invalidPlans,usageComplete:report.usageComplete,inputTokens:report.inputTokens,outputTokens:report.outputTokens,estimatedNeurons:report.estimatedNeurons};
fs.writeFileSync(process.argv[3],JSON.stringify(report,null,2)+'\n');
console.log('ASK_MODEL_SUMMARY '+JSON.stringify(report.summary));
if(report.passed!==cases.length)process.exitCode=1;
