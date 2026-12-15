// Read the four historical production records in the runner only. Neither
// raw questions nor raw model results are logged or uploaded. No journal writes.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import {MODEL,modelInput,parseModelOutput} from './interpreter.mjs';
import {fromDashboard,execute,formatResult,kyivDate} from './core.mjs';
const idx=fromDashboard(JSON.parse(fs.readFileSync(process.argv[2],'utf8'))),outPath=process.argv[3];
const account=process.env.CLOUDFLARE_ACCOUNT_ID.trim(),token=process.env.CLOUDFLARE_API_TOKEN.trim();
assert.ok(/^[a-f0-9]{32}$/i.test(account)&&token);
const base='https://api.cloudflare.com/client/v4/accounts/'+account;
async function request(url,body){
 const res=await fetch(url,{method:body===undefined?'GET':'POST',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},body:body===undefined?undefined:JSON.stringify(body),signal:AbortSignal.timeout(30000)});
 if(!res.ok)throw Error('http_'+res.status);
 const j=await res.json();if(j.success===false||j.errors?.length)throw Error('api_error');
 return j;
}
const dbs=(await request(base+'/d1/database?per_page=100')).result;
const prod=dbs.filter(x=>x.name==='air-alerts-ask-journal-prod'),test=dbs.filter(x=>x.name==='air-alerts-ask-journal-test');
assert.ok(prod.length===1&&test.length===1&&prod[0].uuid!==test[0].uuid,'Separate journal required');
const bindings=(await request(base+'/workers/scripts/air-alerts-ask-journal-prod/settings')).result.bindings;
const b=bindings.find(x=>x.name==='ASK_JOURNAL'&&x.type==='d1');assert.ok(b&&(b.database_id??b.id)===prod[0].uuid,'Production binding mismatch');
const sql="SELECT question,redacted,created_at,stage FROM ask_attempts WHERE created_at<=? AND stage IN ('invalid_plan','unsupported') ORDER BY created_at";
const rows=(await request(base+'/d1/database/'+prod[0].uuid+'/query',{sql,params:[1797363536047]})).result[0].results;
assert.ok(rows.filter(r=>r.stage==='invalid_plan').length===3&&rows.filter(r=>r.stage==='unsupported').length===1,'Original record count mismatch');
assert.ok(rows.every(r=>!r.redacted&&typeof r.question==='string'),'Redacted record must not be replayed');
const utcDay=new Date().toISOString().slice(0,10);
const gql='query($a: String!, $d: Date!) { viewer { accounts(filter: { accountTag: $a }) { aiInferenceAdaptiveGroups(limit: 1, filter: { date: $d }) { count sum { totalNeurons } } } } }';
const quota=(await request('https://api.cloudflare.com/client/v4/graphql',{query:gql,variables:{a:account,d:utcDay}})).data.viewer.accounts;
assert.ok(quota.length===1);
const groups=quota[0].aiInferenceAdaptiveGroups;assert.ok(groups.length<=1);
const used=groups.length?Number(groups[0].sum.totalNeurons):0;
assert.ok(Number.isFinite(used)&&used>=0&&10000-used>=2000,'Free-quota safety threshold; no replay');
let calls=0;
const result=[];
for(let i=0;i<rows.length;i++){
 const r=rows[i],asOf=kyivDate(r.created_at),safe={case:i+1,originalStage:r.stage};
 try{
  calls++;
  const raw=await request(base+'/ai/run/'+MODEL,modelInput(r.question,asOf));
  const p=parseModelOutput(raw.result??raw,r.question,asOf);
  if(r.stage==='unsupported'){
   assert.ok(p.op==='unsupported','Ambiguous question must not guess a city');
   safe.status='PASS';safe.operation='unsupported';
  }else{
   assert.ok(p.op==='weekday_average'&&p.city==='kyiv'&&p.metric==='count'&&p.from===undefined&&p.to===undefined,'Expected count/weekday/all-history plan');
   const a=execute(idx,p);assert.ok(a.allHistory&&a.summary.from===idx.cities.kyiv.start&&a.summary.to===idx.cities.kyiv.end);
   assert.ok(formatResult(a,'uk',false).includes('За всю доступну історію')&&formatResult(a,'en',false).includes('Across the full available history'));
   safe.status='PASS';safe.operation=p.op;safe.metric=p.metric;
  }
 }catch(e){safe.status='FAIL';safe.reason=e instanceof SyntaxError?'json_syntax':e?.name==='AssertionError'?'expectation_failed':'model_or_validation_failed'}
 result.push(safe);console.log('SAFE_REPLAY_CASE',JSON.stringify(safe));
}
const passed=result.every(r=>r.status==='PASS');
fs.writeFileSync(outPath,JSON.stringify({status:passed?'PASS':'FAIL',cases:result,actualModelCalls:calls,productionWrites:0,rawTextExported:false},null,2));
console.log('ASK_WEEKDAY_REAL_REPLAY',passed?'PASS':'FAIL',calls);
if(!passed)process.exitCode=1;
