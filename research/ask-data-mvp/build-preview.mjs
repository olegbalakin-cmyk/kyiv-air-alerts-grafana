import fs from 'node:fs';import path from 'node:path';import assert from 'node:assert/strict';import {fromDashboard,execute,validatePlan} from './core.mjs';
const [dashboardPath,proofPath,outPath]=process.argv.slice(2);
const proof=JSON.parse(fs.readFileSync(proofPath,'utf8')), dashboard=JSON.parse(fs.readFileSync(dashboardPath,'utf8')), idx=fromDashboard(dashboard);
assert.equal(proof.runId,'49368455852');assert.equal(proof.head,'eb056aa24a9a527e6160f19c268c39b5ef7615f7');assert.equal(proof.sourceCommit,'32db3eacac791c0dff3ad53170b613552e45dda3');assert.equal(proof.release,idx.meta.release_manifest_sha256);assert.equal(proof.passed,60);assert.equal(proof.results.length,60);
const examples=proof.results.map(row=>{assert.equal(row.status,'PASS');assert.equal(row.exact,true);assert.equal(row.equivalent,true);return {id:row.id,question:row.question,actual:validatePlan(row.actual)}});
assert.equal(new Set(examples.map(x=>x.id)).size,60);
const base=new URL('./',import.meta.url),read=n=>fs.readFileSync(new URL(n,base),'utf8');
// Embed only the fields needed for deterministic calculations, not the full dashboard.
const compact={schema:idx.schema,meta:idx.meta,cities:Object.fromEntries(Object.entries(idx.cities).map(([k,c])=>[k,{status:c.status,source_type:c.source_type,start:c.start,end:c.end,counts:c.counts,daily_total_alert_duration_seconds:c.daily_total_alert_duration_seconds}]))};
const bundle={index:compact,examples,sourceCommit:proof.sourceCommit,modelRun:proof.runId,modelHead:proof.head};
const escJson=JSON.stringify(bundle).replace(/</g,'\\u003c').replace(/\u2028/g,'\\u2028').replace(/\u2029/g,'\\u2029');
const core=read('core.mjs').replace(/^export /gm,'');
const result=read('preview-offline.html').replace('__BUNDLE__',()=>escJson).replace('__CORE__',()=>core).replace('__UI__',()=>read('preview-offline.js'));
assert.ok(!result.includes('__BUNDLE__')&&!result.includes('__CORE__')&&!result.includes('__UI__'));assert.ok(!result.includes('CLOUDFLARE_API_TOKEN'));fs.mkdirSync(path.dirname(outPath),{recursive:true});fs.writeFileSync(outPath,result);
console.log(JSON.stringify({status:'PASS',examples:examples.length,source:bundle.sourceCommit,generated:idx.meta.generated_at,bytes:Buffer.byteLength(result)}));