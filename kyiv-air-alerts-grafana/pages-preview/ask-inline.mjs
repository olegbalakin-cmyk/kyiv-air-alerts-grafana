/* Protected, user-facing Ask Data. One request per submission, no saved answers. */
import {fromDashboard,validatePlan,execute,formatResult,formatSource,formatDataError,kyivDate,guardClearOrdinal} from './ask-inline-core.mjs?v=20261215-multilingual1';
import {fitOpenPeriods} from './ask-inline-calendar.mjs?v=20261215-multilingual1';
const root=document.getElementById('askInline');if(!root)throw Error('missing ask panel');
const q=id=>root.querySelector('#'+id),input=q('askInlineQuestion'),button=q('askInlineSubmit'),status=q('askInlineStatus'),result=q('askInlineResult'),answer=q('askInlineAnswer'),source=q('askInlineSource'),challenge=q('askInlineChallenge'),form=q('askInlineForm');
const uk=document.documentElement.lang!=='en',lang=uk?'uk':'en';
const T=uk?{loading:'Готуємо відповідь…',data:'Завантажуємо дані…',verifying:'Перевірка безпеки…',error:'Не вдалося отримати відповідь. Спробуйте ще раз трохи пізніше.',limit:'Тимчасовий ліміт запитань. Спробуйте пізніше.',verifyError:'Не вдалося завершити перевірку безпеки. Спробуйте ще раз. Якщо помилка повторюється, перевірте, чи браузер не блокує Cloudflare.',dataError:'Не вдалося підтвердити дані. Спробуйте пізніше.',copied:'Скопійовано.',copyFail:'Виділіть текст відповіді, щоб скопіювати його.'}:{loading:'Preparing your answer…',data:'Loading data…',verifying:'Security check…',error:'Could not answer. Please try again later.',limit:'Temporary question limit reached. Try again later.',verifyError:'The security check did not finish. Please try again. If it persists, check whether your browser is blocking Cloudflare.',dataError:'Could not verify the data. Try again later.',copied:'Copied.',copyFail:'Select the answer text to copy it.'};
const diagnosticText=uk?{network:'Не вдалося з’єднатися із сервером. Перевірте з’єднання та спробуйте ще раз.',timeout:'Сервер не відповів вчасно. Спробуйте ще раз.',model_error:'Мовна модель тимчасово недоступна. Спробуйте пізніше.',model_timeout:'Мовна модель не відповіла вчасно. Спробуйте ще раз.',invalid_plan:'Не вдалося розпізнати запит. Спробуйте переформулювати його.',server_error:'Помилка сервера. Спробуйте пізніше.',challenge_unavailable:'Сервіс перевірки безпеки тимчасово недоступний.',response_error:'Сервер повернув некоректну відповідь.',config_error:'Не вдалося завантажити налаштування сервісу.'}:{network:'Could not connect to the server. Check your connection and try again.',timeout:'The server did not respond in time. Try again.',model_error:'The language model is temporarily unavailable. Try again later.',model_timeout:'The language model did not respond in time. Try again.',invalid_plan:'Could not interpret the question. Try rephrasing it.',server_error:'Server error. Try again later.',challenge_unavailable:'The security check service is temporarily unavailable.',response_error:'The server returned an invalid response.',config_error:'Could not load service configuration.'};
const newRequestId=()=>Array.from(crypto.getRandomValues(new Uint8Array(16)),b=>b.toString(16).padStart(2,'0')).join('');
function classifyTransport(e){return e?.name==='TimeoutError'||e?.name==='AbortError'?'timeout':'network'}
const remoteErrors=new Set(['model_error','model_timeout','invalid_plan','server_error','challenge_unavailable','unavailable_or_invalid_plan']);
function requestErrorText(code,id){const t=code==='rate_limit'?T.limit:code==='challenge'?T.verifyError:code==='data'||code==='episode_source_unverified'?T.dataError:diagnosticText[code]??T.error;return t+' '+(uk?'Код: ':'Ref: ')+id+' ('+code+').'}
let config=null,indexCache=null,busy=false,last='',turnstileLoad=null,widget=null,activeReceipt=null;

const feedback=document.createElement('div');feedback.className='ask-inline-feedback';feedback.hidden=true;
const feedbackLabel=document.createElement('span');feedbackLabel.textContent=uk?'Чи була відповідь корисною?':'Was this answer helpful?';feedback.append(feedbackLabel);
const feedbackButtons=[1,-1].map(v=>{const b=document.createElement('button');b.type='button';b.className='ghost-button';b.textContent=v===1?'👍':'👎';b.setAttribute('aria-label',v===1?(uk?'Так':'Yes'):(uk?'Ні':'No'));b.addEventListener('click',()=>vote(v));feedback.append(b);return b});
result.append(feedback);
const privacy=q('askInlinePrivacy');if(privacy)privacy.textContent=uk?'Запитання можна ставити різними мовами; відповідь — мовою сайту. ШІ розпізнає запит, показники розраховуються за даними сайту. Запитання та відповіді зберігаємо 90 днів для покращення сервісу (щоденне очищення). Не вводьте персональні дані.':'You can ask questions in different languages; answers use the site language. AI interprets questions; figures are calculated from site data. We retain questions and answers for 90 days to improve the service (daily cleanup). Do not enter personal information.';
async function sendJournal(path,payload){
 try{const r=await fetch(new URL(path,config.endpoint),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload),credentials:'omit',cache:'no-store',keepalive:true,signal:AbortSignal.timeout(5000)});return r.ok&&(await r.json()).saved===true}catch{return false}
}
function validReceipt(v){return typeof v==='string'&&/^[a-f0-9]{64}$/.test(v)}
function report(receipt,reportStatus,text,idx,showVote){
 if(!validReceipt(receipt))return;
 const payload={receipt,status:reportStatus,answer:text.slice(0,12000),release:idx?.meta?.release_manifest_sha256??null,generatedAt:idx?.meta?.generated_at??null,language:lang};
 sendJournal('/report',payload).then(saved=>{if(saved&&showVote&&activeReceipt===receipt&&!result.hidden){feedback.hidden=false;feedbackButtons.forEach(b=>b.disabled=false)}})
}
async function vote(value){
 const receipt=activeReceipt;if(!validReceipt(receipt))return;
 feedbackButtons.forEach(b=>b.disabled=true);
 const saved=await sendJournal('/feedback',{receipt,vote:value});
 if(activeReceipt!==receipt)return;
 if(saved){feedbackLabel.textContent=uk?'Дякуємо за оцінку.':'Thanks for your feedback.'}else{feedbackLabel.textContent=uk?'Не вдалося зберегти оцінку.':'Could not save your feedback.'}
 // No retries or duplicate writes.
}

async function getConfig(){
 if(config)return config;
 const r=await fetch(new URL('ask-inline-config.json',import.meta.url),{cache:'no-store',credentials:'omit',signal:AbortSignal.timeout(10000)});
 if(!r.ok)throw Error('config_error');
 const x=await r.json(),ep=new URL(x.endpoint);
 if(x.mode!=='live'||x.origin!==location.origin||ep.protocol!=='https:'||!ep.hostname.endsWith('.workers.dev')||ep.pathname!=='/interpret'||ep.username||ep.password||ep.search||ep.hash||!/^0x[A-Za-z0-9_-]{10,60}$/.test(x.siteKey))throw Error('service');
 const dataUrl=new URL(x.dataUrl,document.baseURI);
 const raw='https://raw.githubusercontent.com/olegbalakin-cmyk/kyiv-air-alerts-grafana/site-prod/kyiv-air-alerts-grafana/data/dashboard_data.json';
 if(dataUrl.href!==raw&&!(x.dataUrl==='data.json'&&dataUrl.origin===location.origin))throw Error('service');
 config={endpoint:ep.href,siteKey:x.siteKey,dataUrl:dataUrl.href};return config;
}
async function loadIndex(cfg){
 if(indexCache&&Date.now()-indexCache.at<120000)return indexCache.index;
 try{const r=await fetch(cfg.dataUrl,{cache:'no-store',credentials:'omit',signal:AbortSignal.timeout(25000)});if(!r.ok)throw Error('source');const index=fromDashboard(await r.json());indexCache={at:Date.now(),index};return index}catch{throw Error('data')}
}
function clearAnswer(){activeReceipt=null;feedback.hidden=true;feedbackLabel.textContent=uk?'Чи була відповідь корисною?':'Was this answer helpful?';feedbackButtons.forEach(b=>b.disabled=true);result.hidden=true;answer.textContent='';source.textContent='';last='';q('askInlineCopy').disabled=true}
function setBusy(on){busy=on;button.disabled=on;input.readOnly=on;form.setAttribute('aria-busy',String(on));root.querySelectorAll('.ask-example').forEach(el=>el.disabled=on)}
function loadTurnstile(){
 if(window.turnstile?.render)return Promise.resolve(window.turnstile);
 if(turnstileLoad)return turnstileLoad;
 turnstileLoad=new Promise((resolve,reject)=>{
  const script=document.createElement('script');
  let done=false;const finish=(error)=>{if(done)return;done=true;clearTimeout(timer);delete window.onAskInlineTurnstileLoaded;if(error){script.remove();turnstileLoad=null;reject(Error('challenge'))}else resolve(window.turnstile)};
  const timer=setTimeout(()=>finish(true),15000);
  window.onAskInlineTurnstileLoaded=()=>finish(!window.turnstile?.render);
  script.src='https://challenges.cloudflare.com/turnstile/v0/api.js?onload=onAskInlineTurnstileLoaded&render=explicit';script.async=true;script.onerror=()=>finish(true);document.head.append(script);
 });return turnstileLoad;
}
function removeWidget(){if(widget!==null&&window.turnstile?.remove){try{window.turnstile.remove(widget)}catch{}}widget=null;challenge.hidden=true;challenge.replaceChildren()}
async function getToken(cfg){
 const ts=await loadTurnstile();removeWidget();challenge.hidden=false;
 return new Promise((resolve,reject)=>{
  let done=false;
  const finish=(err,token)=>{if(done)return;done=true;clearTimeout(timer);if(err)reject(Error('challenge'));else resolve(token)};
  const timer=setTimeout(()=>finish(true),30000);
  try{widget=ts.render(challenge,{sitekey:cfg.siteKey,action:'ask_data',theme:'dark',size:'flexible',appearance:'execute',execution:'render',retry:'never','refresh-expired':'manual','refresh-timeout':'never','unsupported-callback':()=>finish(true),callback:t=>finish(typeof t!=='string'||!t,t),'error-callback':()=>finish(true),'expired-callback':()=>finish(true),'timeout-callback':()=>finish(true)})}catch{finish(true)}
 });
}
async function submit(){
 if(busy)return;const question=input.value.trim();if(question.length<3||question.length>500)return;
 setBusy(true);clearAnswer();status.textContent=T.data;let idx=null;const requestId=newRequestId();
 try{
  let cfg;try{cfg=await getConfig()}catch(e){throw Error(e?.name==='TypeError'||e?.name==='TimeoutError'||e?.name==='AbortError'?classifyTransport(e):'config_error')}idx=await loadIndex(cfg);status.textContent=T.verifying;
  const token=await getToken(cfg);challenge.hidden=true;status.textContent=T.loading;
  let r;try{r=await fetch(cfg.endpoint,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question,token,notice:'journal-v1',requestId}),credentials:'omit',cache:'no-store',signal:AbortSignal.timeout(40000)})}catch(e){throw Error(classifyTransport(e))}
  if(r.status===429)throw Error('rate_limit');if(r.status===403)throw Error('challenge');
  let response;try{response=await r.json()}catch{throw Error('response_error')}
  if(!response||typeof response!=='object'||Array.isArray(response))throw Error('response_error');
  if(response.requestId!==undefined&&response.requestId!==requestId)throw Error('response_error');
  activeReceipt=validReceipt(response.receipt)?response.receipt:null;
  if(!r.ok)throw Error(remoteErrors.has(response.error)?(response.error==='unavailable_or_invalid_plan'?'server_error':response.error):'server_error');
  const today=kyivDate(Date.now()),asOf=response.asOf||today;
  if(!/^\d{4}-\d{2}-\d{2}$/.test(asOf)||asOf>today)throw Error('service');
  const plan=guardClearOrdinal(validatePlan(response.plan),question),effective=validatePlan(fitOpenPeriods(plan,question,asOf,idx));
  let derived=null;
  if(effective.op==='longest_alert'){
   status.textContent=T.data;
   const url=new URL('site_derived.json',cfg.dataUrl);
   try{const d=await fetch(url,{cache:'no-store',credentials:'omit',signal:AbortSignal.timeout(25000)});if(!d.ok)throw Error('data');derived=await d.json()}catch{throw Error('data')}
  }
  const out=execute(idx,effective,derived);
  last=formatResult(out,lang,false);answer.textContent=last;if(out.op!=='unsupported')source.textContent=formatSource(idx.meta.generated_at,lang);result.hidden=false;q('askInlineCopy').disabled=false;status.textContent='';report(activeReceipt,out.op==='unsupported'?'unsupported':out.uncertain?'coverage_gap':'answered',last,idx,true);
 }catch(e){if(String(e.message).startsWith('coverage_gap:')){last=formatDataError(e,lang);answer.textContent=last;if(idx)source.textContent=formatSource(idx.meta.generated_at,lang);result.hidden=false;q('askInlineCopy').disabled=false;status.textContent='';report(activeReceipt,'coverage_gap',last,idx,true)}else{const known=new Set(['rate_limit','challenge','data','episode_source_unverified','network','timeout','model_error','model_timeout','invalid_plan','server_error','challenge_unavailable','response_error','config_error','service']);const code=known.has(e.message)?e.message:'render_error';status.textContent=requestErrorText(code,requestId);report(activeReceipt,(code==='data'||code==='episode_source_unverified')?'data_error':code==='render_error'?'render_error':'service_error',status.textContent,idx,false)}}
 finally{removeWidget();setBusy(false)}
}
form.addEventListener('submit',e=>{e.preventDefault();submit()});
root.querySelectorAll('.ask-example').forEach(el=>el.addEventListener('click',()=>{if(busy)return;input.value=el.textContent.trim();input.focus();status.textContent=''}));
q('askInlineCopy').addEventListener('click',async()=>{if(!last)return;try{await navigator.clipboard.writeText(last+(source.textContent?'\n'+source.textContent:''));status.textContent=T.copied}catch{status.textContent=T.copyFail}});
