import fs from 'node:fs';import path from 'node:path';import assert from 'node:assert/strict';
import {EXAMPLES,pickTwo} from './examples.mjs';
import {fromDashboard,execute,formatResult} from './core.mjs';
import {modelInput,MODEL,parseModelOutput} from './interpreter.mjs';
const [root,out]=process.argv.slice(2);
const index=fromDashboard(JSON.parse(fs.readFileSync(path.join(root,'data.json'),'utf8')));
const derived=JSON.parse(fs.readFileSync(path.join(root,'site_derived.json'),'utf8'));
const asOf='2026-12-15',n=EXAMPLES.length;assert.equal(n,10);
let checks=0;const eq=(a,b)=>{assert.deepEqual(a,b);checks++},ok=(a,m)=>{assert.ok(a,m);checks++};
for(const lang of ['uk','en']){eq(new Set(EXAMPLES.map(x=>x[lang])).size,n);ok(EXAMPLES.every(x=>x[lang].length<500&&x[lang].length>=3))}
const pairs=new Set();
for(let i=0;i<n;i++)for(let j=0;j<n-1;j++){
 const seq=[(i+.5)/n,(j+.5)/(n-1)];const p=pickTwo(EXAMPLES,()=>seq.shift());
 eq(p[0],EXAMPLES[i]);ok(p[0]!==p[1]);eq(seq.length,0);pairs.add(p.map(x=>x.id).join('/'));
}eq(pairs.size,n*(n-1));
const rows=[];let calls=0;
function canonical(p){return ['last_clear_day','last_clear_weekend'].includes(p.op)?{...p,ordinal:p.ordinal??1}:p}
const account=process.env.CLOUDFLARE_ACCOUNT_ID?.trim(),token=process.env.CLOUDFLARE_API_TOKEN?.trim();
assert.ok(/^[a-f0-9]{32}$/i.test(account||'')&&token);
try{
 for(const ex of EXAMPLES){
  const result=execute(index,ex.plan,derived);
  ok(result.op!=='unsupported'&&!result.uncertain,ex.id);
  if(ex.plan.op.startsWith('last_clear_'))ok(result.dates?.length,ex.id+' no qualifying date');
  for(const lang of ['uk','en']){
   const q=ex[lang];ok(formatResult(result,lang,false).length>20,ex.id);
   const res=await fetch('https://api.cloudflare.com/client/v4/accounts/'+account+'/ai/run/'+MODEL,{method:'POST',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},body:JSON.stringify(modelInput(q,asOf)),signal:AbortSignal.timeout(30000)});
   calls++;if(!res.ok)throw Error('MODEL_HTTP_'+res.status);
   const j=await res.json();assert.notEqual(j.success,false);
   const plan=parseModelOutput(j.result??j,q,asOf);
   eq(canonical(plan),canonical(ex.plan));
   eq(execute(index,plan,derived),result);
   rows.push({id:ex.id,lang,status:'PASS',plan});
   console.log('ASK_EXAMPLE_REAL_MODEL_PASS',ex.id,lang);
  }
 }
 fs.writeFileSync(out,JSON.stringify({status:'PASS',checks,orderedPairs:pairs.size,calls,rows},null,2));
 console.log('ASK_RANDOM_EXAMPLES_CASES_PASS',checks,calls);
}catch(e){fs.writeFileSync(out,JSON.stringify({status:'FAIL',checks,calls,rows,error:String(e.message).slice(0,2000)},null,2));throw e}
