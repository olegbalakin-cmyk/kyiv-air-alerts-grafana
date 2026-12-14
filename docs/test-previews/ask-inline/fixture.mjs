import fs from 'node:fs';import assert from 'node:assert/strict';import {fromDashboard,validatePlan,execute,formatResult} from './ask-inline-core.mjs';
const [dashboard,proof,out]=process.argv.slice(2),idx=fromDashboard(JSON.parse(fs.readFileSync(dashboard,'utf8'))),p=JSON.parse(fs.readFileSync(proof,'utf8'));
assert.equal(p.runId,'49368455852');assert.equal(p.head,'eb056aa24a9a527e6160f19c268c39b5ef7615f7');assert.equal(p.sourceCommit,'32db3eacac791c0dff3ad53170b613552e45dda3');assert.equal(p.release,idx.meta.release_manifest_sha256);assert.equal(p.passed,60);assert.equal(p.results.length,60);
const examples=p.results.map(row=>{assert.equal(row.status,'PASS');assert.equal(row.exact,true);assert.equal(row.equivalent,true);return{id:row.id,question:row.question,actual:validatePlan(row.actual)}});
const compact={schema:idx.schema,meta:idx.meta,cities:Object.fromEntries(Object.entries(idx.cities).map(([k,c])=>[k,{status:c.status,source_type:c.source_type,start:c.start,end:c.end,counts:c.counts,daily_total_alert_duration_seconds:c.daily_total_alert_duration_seconds}]))};
for(const id of [1,9,3,11]){const e=examples.find(x=>x.id===id);assert.ok(e);const result=execute(idx,e.actual);assert.ok(formatResult(result,id===1||id===9?'uk':'en').length>20)}
assert.equal(execute(idx,examples.find(x=>x.id===1).actual).summary.count,224);
fs.writeFileSync(out,JSON.stringify({mode:'preview',sourceCommit:p.sourceCommit,index:compact,examples}));
console.log('ASK_INLINE_FIXTURE_PASS');
