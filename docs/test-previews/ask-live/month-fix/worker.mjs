import { MODEL, modelInput, parseModelOutput } from './interpreter.mjs';
import {kyivDate} from './core.mjs';
export default {async fetch(request,env){
 const origin=request.headers.get('Origin'), allowed=env.ALLOWED_ORIGIN;
 const headers={'Content-Type':'application/json','Cache-Control':'no-store','Vary':'Origin'};
 if(origin&&origin===allowed){headers['Access-Control-Allow-Origin']=origin;headers['Access-Control-Allow-Methods']='POST, OPTIONS';headers['Access-Control-Allow-Headers']='Content-Type'}
 const reply=(body,status=200)=>new Response(JSON.stringify(body),{status,headers});
 if(!allowed||origin!==allowed)return reply({error:'origin'},403);
 if(request.method==='OPTIONS')return new Response(null,{status:204,headers});
 if(request.method!=='POST'||new URL(request.url).pathname!=='/interpret')return reply({error:'method'},405);
 if(!env.AI||!env.ASK_RATE||!env.TURNSTILE_SECRET||!env.TURNSTILE_HOSTNAME)return reply({error:'not_configured'},503);
 try{
  if(!request.headers.get('Content-Type')?.startsWith('application/json'))return reply({error:'content_type'},415);
  const reader=request.body?.getReader();if(!reader)return reply({error:'body'},400);let length=0,parts=[];while(true){const r=await reader.read();if(r.done)break;length+=r.value.byteLength;if(length>6000){await reader.cancel();return reply({error:'too_long'},413)}parts.push(r.value)}const bytes=new Uint8Array(length);let at=0;for(const p of parts){bytes.set(p,at);at+=p.length}
  const b=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes));if(!b||typeof b!=='object'||Array.isArray(b)||Object.keys(b).sort().join(',')!=='question,token'||typeof b.question!=='string'||b.question.trim().length<3||b.question.length>500||typeof b.token!=='string'||!b.token.trim()||b.token.length>2048)return reply({error:'invalid_question'},400);
  const ip=request.headers.get('CF-Connecting-IP');if(!ip)return reply({error:'identity'},403);
  const limit=await env.ASK_RATE.limit({key:ip});if(!limit.success)return reply({error:'rate_limit'},429);
  const check=await fetch('https://challenges.cloudflare.com/turnstile/v0/siteverify',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({secret:env.TURNSTILE_SECRET,response:b.token,remoteip:ip}),signal:AbortSignal.timeout(8000)});
  if(!check.ok)return reply({error:'challenge'},403);
  const verified=await check.json();if(!verified.success||verified.hostname!==env.TURNSTILE_HOSTNAME||verified.action!=='ask_data')return reply({error:'challenge'},403);
  const asOf=kyivDate(Date.now());
  const output=await env.AI.run(MODEL,modelInput(b.question,asOf));
  const plan=parseModelOutput(output,b.question,asOf);return reply({plan,asOf});
 }catch(e){return reply({error:'unavailable_or_invalid_plan'},503)}
}};