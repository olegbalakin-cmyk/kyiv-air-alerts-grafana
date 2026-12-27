import * as n from './ask-inline-core.mjs'
import * as old from './baseline-core.mjs'
import fs from 'node:fs'
import assert from 'node:assert/strict'
const [data,derived]=process.argv.slice(2).map(p=>JSON.parse(fs.readFileSync(p,'utf8')))
const idx=n.fromDashboard(data);
let parity=0,unavailable=0
for(const city of Object.keys(n.CITIES)){
 const p={op:'longest_alert',city};
 let prior;try{prior=old.execute(idx,p,derived)}catch(e){prior={error:e.message}}
 let next;try{next=n.execute(idx,p,derived)}catch(e){next={error:e.message}}
 assert.deepEqual(next,prior,city);parity++;
 if(prior.error)continue;
 const shortest=n.execute(idx,{op:'shortest_alert',city},derived);
 assert.equal(shortest.unavailable,true,city);assert.equal(shortest.value,null,city);
 unavailable++;
}
assert.equal(parity,23);assert.ok(unavailable>0);
assert.ok(n.formatResult(n.execute(idx,{op:'shortest_alert',city:'kyiv'},derived),'uk',false).includes('ще немає мінімальної тривалості'));
console.log('PINNED_DATA_PASS',{parity,unavailable});
