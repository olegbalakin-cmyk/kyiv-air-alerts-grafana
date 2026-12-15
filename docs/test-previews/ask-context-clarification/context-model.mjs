import fs from 'node:fs';import assert from 'node:assert/strict';
import {MODEL,modelInput,parseModelOutput} from './interpreter.mjs';
import {CASES} from './context-test.mjs';
const account=process.env.CLOUDFLARE_ACCOUNT_ID?.trim(),token=process.env.CLOUDFLARE_API_TOKEN?.trim();
assert.ok(/^[a-f0-9]{32}$/i.test(account||'')&&token);
async function request(url,body){const r=await fetch(url,{method:'POST',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},body:JSON.stringify(body),signal:AbortSignal.timeout(30000)});if(!r.ok)throw Error('http_'+r.status);const j=await r.json();if(j.success===false||j.errors?.length)throw Error('api_error');return j}
const gql='query($a: String!, $d: Date!) { viewer { accounts(filter: { accountTag: $a }) { aiInferenceAdaptiveGroups(limit: 1, filter: { date: $d }) { count sum { totalNeurons } } } } }';
const quota=(await request('https://api.cloudflare.com/client/v4/graphql',{query:gql,variables:{a:account,d:new Date().toISOString().slice(0,10)}})).data.viewer.accounts;
assert.equal(quota.length,1);const groups=quota[0].aiInferenceAdaptiveGroups;assert.ok(groups.length<=1);
const used=groups.length?Number(groups[0].sum.totalNeurons):0;assert.ok(Number.isFinite(used)&&used>=0&&10000-used>=3000,'Free quota safety threshold');
const rows=[];
for(const [q,_,expected] of CASES.slice(0,6)){const j=await request('https://api.cloudflare.com/client/v4/accounts/'+account+'/ai/run/'+MODEL,modelInput(q,'2026-12-15'));const plan=parseModelOutput(j.result??j,q,'2026-12-15');rows.push({q,plan,expected});fs.writeFileSync(process.env.CONTEXT_MODEL_PROOF,JSON.stringify({status:'PENDING',calls:rows.length,rows},null,2));assert.deepEqual(plan,expected);console.log('CONTEXT_REAL_MODEL_PASS',rows.length)}
fs.writeFileSync(process.env.CONTEXT_MODEL_PROOF,JSON.stringify({status:'PASS',calls:rows.length,rows},null,2));
