import assert from 'node:assert/strict';import worker from './worker.mjs';
const origin='https://olegbalakin-cmyk.github.io',host='olegbalakin-cmyk.github.io',url='https://isolated-preview.example/interpret';
const plan={op:'total',city:'kyiv',metric:'count',from:'2026-10-01',to:'2026-10-31'};const question='How many alerts started in Kyiv during October 2026?';
let aiCalls=0,verifyCalls=0,rateCalls=0,checks=0,allow=true,verification={success:true,hostname:host,action:'ask_data'},model={choices:[{message:{content:JSON.stringify(plan)}}]},fetchFails=false;
const originalFetch=globalThis.fetch;
globalThis.fetch=async (u,o)=>{assert.equal(u,'https://challenges.cloudflare.com/turnstile/v0/siteverify');verifyCalls++;const b=JSON.parse(o.body);assert.equal(b.secret,'local-mock-secret');assert.equal(b.remoteip,'192.0.2.1');assert.equal(b.response,'local-test-token');if(fetchFails)throw Error('offline');return new Response(JSON.stringify(verification),{status:200})};
const env={ALLOWED_ORIGIN:origin,TURNSTILE_HOSTNAME:host,TURNSTILE_SECRET:'local-mock-secret',ASK_RATE:{limit:async ({key})=>{assert.equal(key,'192.0.2.1');rateCalls++;return {success:allow}}},AI:{run:async (name,input)=>{assert.equal(name,'@cf/google/gemma-4-26b-a4b-it');assert.equal(input.messages.at(-1).content,question);assert.equal(input.max_completion_tokens,384);aiCalls++;return model}}};
const req=(opts={})=>new Request(opts.url||url,{method:opts.method||'POST',headers:{Origin:origin,'Content-Type':'application/json','CF-Connecting-IP':'192.0.2.1',...opts.headers},...((opts.method==='OPTIONS'||opts.method==='GET')?{}:{body:opts.body===undefined?JSON.stringify({question,token:'local-test-token'}):opts.body})});
async function check(opts,status,error,bindings=env){const n=aiCalls;const response=await worker.fetch(req(opts),bindings);assert.equal(response.status,status);if(error)assert.equal((await response.json()).error,error);if(status!==200)assert.equal(aiCalls,n,'rejected request must not call AI');checks++;return response}
try{
 await check({headers:{Origin:'https://other.example'}},403,'origin');
 const preflight=await check({method:'OPTIONS'},204);assert.equal(preflight.headers.get('Access-Control-Allow-Origin'),origin);checks++;
 await check({method:'GET'},405,'method');await check({url:'https://isolated-preview.example/elsewhere'},405,'method');
 await check({},503,'not_configured',{...env,TURNSTILE_SECRET:''});
 await check({headers:{'Content-Type':'text/plain'}},415,'content_type');
 for(const b of [null,[],{question},{question,token:''},{question:'x',token:'local-test-token'},{question,token:'local-test-token',extra:1},{question:'x'.repeat(501),token:'local-test-token'}])await check({body:JSON.stringify(b)},400,'invalid_question');
 await check({body:'x'.repeat(6100)},413,'too_long');
 allow=false;await check({},429,'rate_limit');allow=true;
 for(const v of [{success:false},{success:true,hostname:'elsewhere.example',action:'ask_data'},{success:true,hostname:host,action:'wrong'}]){verification=v;await check({},403,'challenge')}
 verification={success:true,hostname:host,action:'ask_data'};fetchFails=true;await check({},503,'unavailable_or_invalid_plan');fetchFails=false;
 const ok=await check({},200);assert.deepEqual((await ok.json()).plan,plan);assert.equal(aiCalls,1);checks+=2;
 model={choices:[{message:{content:'{"op":"not_allowed"}'}}]};const n=aiCalls;const bad=await worker.fetch(req(),env);assert.equal(bad.status,503);assert.equal(aiCalls,n+1);checks+=2;
 console.log('ASK_RUNTIME_UNIT_PASS '+JSON.stringify({checks,simulatedModelCalls:aiCalls,verificationCalls:verifyCalls,realModelCalls:0}));
}finally{globalThis.fetch=originalFetch}
