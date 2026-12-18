import {pathToFileURL} from 'node:url'
import assert from 'node:assert/strict'
const {default:worker}=await import(pathToFileURL(process.argv[2]).href);
let calls=0,checks=0,admit=true;
globalThis.fetch=async()=>{checks++;return Response.json({success:admit,action:'ask_data',hostname:'example.org'})}
const env={AI:{run:async()=>{calls++;return {response:'{"op":"clarify","field":"city"}'}}},ALLOWED_ORIGIN:'https://example.org',TURNSTILE_HOSTNAME:'example.org',TURNSTILE_SECRET:'mock',ASK_RATE:{limit:async()=>({success:true})}};
async function ask(question){
 const r=await worker.fetch(new Request('https://example.org/interpret',{method:'POST',headers:{Origin:env.ALLOWED_ORIGIN,'Content-Type':'application/json','CF-Connecting-IP':'192.0.2.1'},body:JSON.stringify({token:'test',notice:'journal-v1',question})}),env,{waitUntil(){}})
 return await r.json()
}
const q='Якою була найкоротша тривога в Києві з початку спостережень?';
admit=false;assert.equal((await ask(q)).error,'challenge');admit=true;
assert.deepEqual((await ask(q)).plan,{op:'shortest_alert',city:'kyiv'});
assert.deepEqual((await ask('How long was the shortest single air raid alert in Kyiv since records began?')).plan,{op:'shortest_alert',city:'kyiv'});
assert.deepEqual((await ask('Найкоротша тривога')).plan,{op:'clarify',field:'city'});
assert.deepEqual((await ask('Shortest alert in Kyiv last month')).plan,{op:'unsupported'});
assert.deepEqual((await ask('Якою була найдовша тривога в Києві з початку спостережень?')).plan,{op:'longest_alert',city:'kyiv'});
assert.deepEqual((await ask('Коли була перша тривога в Києві?')).plan,{op:'first_alert',city:'kyiv'});
assert.deepEqual((await ask('When was the last air raid alert in Kyiv?')).plan,{op:'last_alert',city:'kyiv'});
assert.equal(calls,0);assert.equal(checks,8);
console.log('MOCK_WORKER_PASS: 7 plans, protection, zero model calls');
