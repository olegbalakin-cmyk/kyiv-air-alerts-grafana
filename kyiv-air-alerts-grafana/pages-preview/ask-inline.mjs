/* Protected, user-facing Ask Data. One request per submission, no saved answers. */
import {detectedCities,CITIES,dayNum,iso,fromDashboard,validatePlan,execute,formatResult,formatSource,formatDataError,kyivDate,guardClearOrdinal,formatClarification,makeClarificationContext,resolveClarificationInput} from './ask-inline-core.mjs?v=20261218-episode-records1';
import {fitOpenPeriods,episodeExtremumPlan} from './ask-inline-calendar.mjs?v=20261218-episode-records1';
const root=document.getElementById('askInline');if(!root)throw Error('missing ask panel');
const q=id=>root.querySelector('#'+id),input=q('askInlineQuestion'),button=q('askInlineSubmit'),status=q('askInlineStatus'),result=q('askInlineResult'),answer=q('askInlineAnswer'),source=q('askInlineSource'),challenge=q('askInlineChallenge'),form=q('askInlineForm');
const uk=document.documentElement.lang!=='en',lang=uk?'uk':'en';
const T=uk?{loading:'Готуємо відповідь…',data:'Завантажуємо дані…',verifying:'Перевірка безпеки…',error:'Не вдалося отримати відповідь. Спробуйте ще раз трохи пізніше.',limit:'Тимчасовий ліміт запитань. Спробуйте пізніше.',verifyError:'Не вдалося завершити перевірку безпеки. Спробуйте ще раз. Якщо помилка повторюється, перевірте, чи браузер не блокує Cloudflare.',dataError:'Не вдалося підтвердити дані. Спробуйте пізніше.',copied:'Скопійовано.',copyFail:'Виділіть текст відповіді, щоб скопіювати його.'}:{loading:'Preparing your answer…',data:'Loading data…',verifying:'Security check…',error:'Could not answer. Please try again later.',limit:'Temporary question limit reached. Try again later.',verifyError:'The security check did not finish. Please try again. If it persists, check whether your browser is blocking Cloudflare.',dataError:'Could not verify the data. Try again later.',copied:'Copied.',copyFail:'Select the answer text to copy it.'};
const diagnosticText=uk?{network:'Не вдалося з’єднатися із сервером. Перевірте з’єднання та спробуйте ще раз.',timeout:'Сервер не відповів вчасно. Спробуйте ще раз.',model_error:'Мовна модель тимчасово недоступна. Спробуйте пізніше.',model_timeout:'Мовна модель не відповіла вчасно. Спробуйте ще раз.',invalid_plan:'Уточніть місто, показник (кількість тривог або час під тривогою) та, за потреби, період.',server_error:'Помилка сервера. Спробуйте пізніше.',challenge_unavailable:'Сервіс перевірки безпеки тимчасово недоступний.',response_error:'Сервер повернув некоректну відповідь.',config_error:'Не вдалося завантажити налаштування сервісу.'}:{network:'Could not connect to the server. Check your connection and try again.',timeout:'The server did not respond in time. Try again.',model_error:'The language model is temporarily unavailable. Try again later.',model_timeout:'The language model did not respond in time. Try again.',invalid_plan:'Specify the city, metric (alert count or time under alert), and a period if needed.',server_error:'Server error. Try again later.',challenge_unavailable:'The security check service is temporarily unavailable.',response_error:'The server returned an invalid response.',config_error:'Could not load service configuration.'};
const newRequestId=()=>Array.from(crypto.getRandomValues(new Uint8Array(16)),b=>b.toString(16).padStart(2,'0')).join('');
function classifyTransport(e){return e?.name==='TimeoutError'||e?.name==='AbortError'?'timeout':'network'}
const remoteErrors=new Set(['model_error','model_timeout','invalid_plan','server_error','challenge_unavailable','unavailable_or_invalid_plan']);
function requestErrorText(code,id){const t=code==='rate_limit'?T.limit:code==='challenge'?T.verifyError:code==='data'||code==='episode_source_unverified'?T.dataError:diagnosticText[code]??T.error;return t+' '+(uk?'Код: ':'Ref: ')+id+' ('+code+').'}
let config=null,indexCache=null,busy=false,last='',turnstileLoad=null,widget=null,activeReceipt=null,pendingClarification=null;
const originalPlaceholder=input.getAttribute('placeholder')||'';
const newQuestionControl=document.createElement('button');newQuestionControl.type='button';newQuestionControl.id='askInlineNewQuestion';newQuestionControl.className='ghost-button';newQuestionControl.style.marginTop='8px';newQuestionControl.textContent=uk?'Нове запитання':'New question';newQuestionControl.hidden=true;
result.insertAdjacentElement('afterend',newQuestionControl);
function resetClarification(){pendingClarification=null;input.placeholder=originalPlaceholder;newQuestionControl.hidden=true}
newQuestionControl.addEventListener('click',()=>{if(busy)return;resetClarification();clearAnswer();input.value='';status.textContent='';input.focus()});
function showClarification(plan,question,rounds,idx){
 pendingClarification=makeClarificationContext(question,plan.field,rounds);
 last=pendingClarification?formatClarification(plan.field,lang):(uk?'Не вдалося завершити уточнення. Сформулюйте повне запитання з містом, показником і, за потреби, періодом.':'Could not complete the clarification. Ask a full question with the city, metric, and period if needed.');
 if(pendingClarification){input.value='';input.placeholder=formatClarification(plan.field,lang,true);newQuestionControl.hidden=false;newQuestionControl.disabled=busy;input.focus()}else resetClarification();
 answer.textContent=last;source.textContent='';result.hidden=false;status.textContent='';q('askInlineCopy').disabled=true;feedback.hidden=true;
 report(activeReceipt,'unsupported',last,idx,false);
}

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
function setBusy(on){busy=on;button.disabled=on;newQuestionControl.disabled=on;input.readOnly=on;form.setAttribute('aria-busy',String(on));root.querySelectorAll('.ask-example').forEach(el=>el.disabled=on)}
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
 if(busy)return;const typed=input.value.trim();if(typed.length<3||typed.length>500)return;
 const context=resolveClarificationInput(typed,pendingClarification);
 if(context.tooLong){status.textContent=uk?'Запитання разом з уточненням перевищує 500 символів. Почніть нове, коротше запитання.':'The question and clarification exceed 500 characters. Start a new, shorter question.';return}
 if(!context.followup)resetClarification();
 const question=context.question;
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
  const hybrid=hybridAnswer(question,idx);
  if(hybrid){
   if(hybrid.field){showClarification({op:'clarify',field:hybrid.field},question,context.rounds,idx);return}
   resetClarification();last=hybrid.text;answer.textContent=last;source.textContent=hybrid.status==='answered'?formatSource(idx.meta.generated_at,lang):'';result.hidden=false;q('askInlineCopy').disabled=false;status.textContent='';report(activeReceipt,hybrid.status,last,idx,true);return
  }
  const decoded=validatePlan(episodeExtremumPlan(question,asOf)??response.plan);
  if(decoded.op==='clarify'){showClarification(decoded,question,context.rounds,idx);return}
  resetClarification();
  const plan=guardClearOrdinal(decoded,question),effective=validatePlan(fitOpenPeriods(plan,question,asOf,idx));
  let derived=null;
  if(['longest_alert','shortest_alert','first_alert','last_alert'].includes(effective.op)){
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
const october={from:'2026-10-01',to:'2026-10-31'},november={from:'2026-11-01',to:'2026-11-30'};
const EXAMPLES=[
 {id:'count',uk:'Скільки повітряних тривог почалося в Києві у жовтні 2026 року?',en:'How many air raid alerts started in Kyiv in October 2026?',plan:{op:'total',city:'kyiv',metric:'count',...october}},
 {id:'clear-day',uk:'Коли у Києві востаннє був день без тривог?',en:'When was the last day without air raid alerts in Kyiv?',plan:{op:'last_clear_day',city:'kyiv'}},
 {id:'duration',uk:'Скільки часу Харків провів під тривогою в листопаді 2026 року?',en:'How much time did Kharkiv spend under air raid alerts in November 2026?',plan:{op:'total',city:'kharkiv',metric:'seconds',...november}},
 {id:'comparison',uk:'Порівняй кількість початків тривог у Львові й Одесі за жовтень 2026 року.',en:'Compare the number of air raid alert starts in Lviv and Odesa in October 2026.',plan:{op:'compare',city:'lviv',metric:'count',...october,other_city:'odesa',other_from:october.from,other_to:october.to}},
 {id:'rank',uk:'У якому з усіх 23 міст у листопаді 2026 року було найбільше часу під тривогою?',en:'Which of all 23 cities spent the most time under air raid alerts in November 2026?',plan:{op:'rank',city:'all',metric:'seconds',direction:'max',...november}},
 {id:'extreme-day',uk:'У який день жовтня 2026 року у Дніпрі почалося найбільше тривог?',en:'On which day in October 2026 did the most air raid alerts start in Dnipro?',plan:{op:'extreme_day',city:'dnipro',metric:'count',direction:'max',...october}},
 {id:'longest-alert',uk:'Якою була найдовша тривога в Києві з початку спостережень?',en:'How long was the longest single air raid alert in Kyiv since records began?',plan:{op:'longest_alert',city:'kyiv'}},
 {id:'clear-weekend',uk:'Коли в Києві востаннє були вихідні без тривог?',en:'When was the last alert-free weekend in Kyiv?',plan:{op:'last_clear_weekend',city:'kyiv'}},
 {id:'weekdays',uk:'Покажи середній час під тривогою за днями тижня у Львові за жовтень 2026 року.',en:'Show the average daily time under air raid alerts by weekday in Lviv in October 2026.',plan:{op:'weekday_average',city:'lviv',metric:'seconds',...october}},
 {id:'penultimate',uk:'Коли у Дніпрі був передостанній день без тривог?',en:'When was the second-to-last alert-free day in Dnipro?',plan:{op:'last_clear_day',city:'dnipro',ordinal:2}}
];
function pickTwo(pool,random=Math.random){
 if(pool.length<2)throw new Error('need two examples');
 const first=Math.floor(random()*pool.length);
 const slot=Math.floor(random()*(pool.length-1));
 const second=slot>=first?slot+1:slot;
 return [pool[first],pool[second]];
}

const exampleButtons=[...root.querySelectorAll('.ask-example')];
if(exampleButtons.length===2)pickTwo(EXAMPLES).forEach((example,i)=>{exampleButtons[i].textContent=example[lang];exampleButtons[i].dataset.exampleId=example.id});
root.querySelectorAll('.ask-example').forEach(el=>el.addEventListener('click',()=>{if(busy)return;if(pendingClarification){resetClarification();clearAnswer()}input.value=el.textContent.trim();input.focus();status.textContent=''}));
q('askInlineCopy').addEventListener('click',async()=>{if(!last)return;try{await navigator.clipboard.writeText(last+(source.textContent?'\n'+source.textContent:''));status.textContent=T.copied}catch{status.textContent=T.copyFail}});

const forms=new Set(["скільки днів у CITY в MONTH YEAR почалася хоча б одна тривога","скільки днів у CITY у MONTH YEAR не почалося жодної тривоги","how many days were completely alert-free in CITY in MONTH YEAR","скільки днів у CITY у MONTH YEAR були тривоги включно з перехідними","яка найдовша серія днів поспіль без тривог у CITY за YEAR рік","у які місяці YEAR року в CITY кількість тривог була принаймні вдвічі більшою ніж у попередньому місяці того ж року","який відсоток днів у CITY у MONTH YEAR минув повністю без тривог","what percentage of days had at least one alert start in CITY in MONTH YEAR","назви дати коли в CITY не почалося жодної тривоги у MONTH YEAR","скільки діб у CITY за MONTH YEAR було по 3 або більше початків тривог","longest streak of days with no new alert starts in CITY in MONTH YEAR","у CITY скільки днів за MONTH YEAR під тривогою провели понад дві години","перелічи дати з понад двома годинами під тривогою у CITY за MONTH YEAR","у скількох місяцях у CITY у YEAR році кількість тривог була принаймні на 50% вище за середньомісячну за рік","list months in CITY in YEAR with alert duration at least 50% above the annual monthly average","скільки днів у CITY в MONTH YEAR було рівно три початки тривог","скільки днів у CITY в MONTH YEAR було менше трьох тривог","скільки днів у CITY за MONTH YEAR тривоги тривали не більше двох годин сумарно","скільки днів у CITY за MONTH YEAR хоча б одна окрема тривога тривала понад дві години","скільки днів у CITY за MONTH YEAR було понад три тривоги","скільки днів у CITY у MONTH YEAR не почалося жодної нової тривоги але тривала вчорашня","скільки днів у CITY за MONTH YEAR були тривоги тільки до 8 ранку","скільки днів у CITY у MONTH YEAR не було тривог у вихідні","скільки днів поспіль у CITY не було тривог станом на 31 MONTH YEAR включно","скільки днів у CITY в першій половині MONTH YEAR минуло без тривог","скільки днів без тривог у CITY з 29 MONTH по 2 MONTH YEAR включно","скільки днів без тривог у CITY за MONTH YEAR","скільки днів без тривог було у CITY в MONTH YEAR","скільки днів у CITY у MONTH YEAR були без тривог а в CITY з тривогами","скільки днів без тривог у київській області у MONTH YEAR","скільки днів без тривог у місті CITY в MONTH YEAR","скільки днів у MONTH YEAR не було тривог","скільки днів у CITY у YEAR тривало повітряне затишшя в середньому між тривогами","у які місяці YEAR року в CITY було рівно вдвічі більше тривог ніж у попередньому місяці","у які місяці YEAR року в CITY було вдвічі менше тривог ніж у попередньому місяці","який відсоток днів із тривогами у CITY у MONTH YEAR мали понад дві години під тривогою","how many days in CITY in MONTH YEAR had no alert starts","скільки днів у CITY в MONTH YEAR минуло без відбоїв","скільки днів у CITY протягом MONTH YEAR не були повністю без тривог","скільки днів у CITY за MONTH YEAR було без тривог або з тривогами менше 10 хвилин","скільки днів у CITY у MONTH YEAR з тривогами на кожні 100 днів без тривог"])
const months=/січ[а-яі]*|лют[а-яі]*|берез[а-яі]*|квіт[а-яі]*|трав[а-яі]*|черв[а-яі]*|лип[а-яі]*|серп[а-яі]*|верес[а-яі]*|жовт[а-яі]*|листопад[а-яі]*|груд[а-яі]*|january|february|march|april|may|june|july|august|september|october|november|december/gu
const roots='січ лют берез квіт трав черв лип серп верес жовт листопад груд january february march april may june july august september october november december'.split(' ')
const pad=n=>String(n).padStart(2,'0')
function bounds(q){
 const years=q.match(/\b20\d\d\b/g)||[],ms=[...q.matchAll(months)]
 if(years.length!==1||ms.length>2)return null
 const y=years[0]
 if(!ms.length)return [y+'-01-01',y+'-12-31']
 const dates=ms.map(m=>{
 let month=roots.findIndex(s=>m[0].startsWith(s))%12+1
 let d=q.slice(0,m.index).match(/\b(\d{1,2})\s*$/)?.[1]
 let key=y+'-'+pad(month)
 if(d)dayNum(key+'-'+pad(d))
 return [key,d?key+'-'+pad(d):null]
 })
 if(ms.length===2)return dates.every(x=>x[1])?dates.map(x=>x[1]):null
 let [k,date]=dates[0]
 if(date)return [/станом на/.test(q)?k+'-01':date,date]
 return [k+'-01',/першій половині/.test(q)?k+'-15':iso(dayNum(k+'-01')+new Date(Date.UTC(+y,+k.slice(5),0)).getUTCDate()-1)]
}
function annual(values,filter){
 const sum=values.reduce((a,b)=>a+b,0)
 if(filter==='mean150'&&!sum)return 'undefined_ratio'
 return values.flatMap((x,i)=>{
 const v=values[i-1]
 const ok=filter==='mean150'?2*x*values.length>=3*sum:v>0&&(filter==='half'?2*x===v:filter==='twice'?x===2*v:x>=2*v)
 return ok?[i+1]:[]
 })
}
function interpret(question,plan,idx){
 const q=question.toLowerCase(),cities=detectedCities(q)
 if(/ночей|nights|tomorrow|відбоїв|окрема тривога|до \d+ ранку|між тривогами|област/.test(q))return 'unsupported'
 if(/\b20\d{2}-(?:00|1[3-9]|[2-9]\d)\b/.test(q))return 'invalid_date'
 if(!cities.length)return 'city'
 const correction=/не (?:в|у) .+?, а (?:в|у) /.test(q)
 const joint=cities.length===2&&/без тривог,? а (в|у) .+ з тривогами/.test(q)
 if(cities.length>1&&!correction&&!joint)return 'clarify'
 const city=joint?cities[0]:cities.at(-1),c=idx.cities[city]
 let range
 try{range=bounds(q)}catch{return 'invalid_date'}
 if(!/днів|days|діб|дати|вдвічі|місяцях|list months/.test(q)){
 if(!plan||plan.city!==city)return 'clarify'
 if(correction&&plan.op==='compare'&&plan.metric==='count'&&range)plan={op:'total',city,metric:'count',from:range[0],to:range[1]}
 if(range&&(plan.from!==range[0]||plan.to!==range[1]))return 'clarify'
 execute(idx,plan)
 return plan
 }
 if(!range||range[0]>range[1]||/другій половині|крім|за винятком/.test(q))return 'clarify'
 let [from,to]=range
 if(from<c.start||to>c.end)return 'coverage_gap'
 const trailing=/станом на/.test(q)&&/поспіль/.test(q)
 if(trailing)from=c.start
 let rows=[]
 for(let n=dayNum(from);n<=dayNum(to);n++){
 let i=n-dayNum(c.start),x=c.counts[i],s=c.daily_total_alert_duration_seconds[i]
 if(!Number.isFinite(x)||!Number.isFinite(s))return 'coverage_gap'
 rows.push({date:iso(n),x,s,active:x>0||s>0,weekend:[0,6].includes(new Date(n*86400000).getUTCDay())})
 }
 if(/вдвічі|50%/.test(q)){
 if(!from.endsWith('01-01')||!to.endsWith('12-31'))return 'clarify'
 let totals=Array(12).fill(0)
 for(let r of rows)totals[+r.date.slice(5,7)-1]+=/duration|триваліст/.test(q)?r.s:r.x
 let method=/50%/.test(q)?'mean150':/менше/.test(q)?'half':/рівно/.test(q)?'twice':/принаймні/.test(q)?'double_previous':null
 if(!method)return 'clarify'
 let matches=annual(totals,method)
 if(typeof matches==='string')return matches
 return /скількох/.test(q)?matches.length:matches.map(m=>from.slice(0,5)+pad(m))
 }
 if(joint){
 const other=idx.cities[cities[1]]
 if(from<other.start||to>other.end)return 'coverage_gap'
 return rows.filter(r=>{
 const i=dayNum(r.date)-dayNum(other.start)
 return !r.active&&(other.counts[i]>0||other.daily_total_alert_duration_seconds[i]>0)
 }).length
 }
 const ratio=q.match(/з тривогами на кожні (\d+) днів без тривог/)
 if(ratio){
 const active=rows.filter(r=>r.active).length
 return active===rows.length?'undefined_ratio':active*Number(ratio[1])/(rows.length-active)
 }
 if(/вихідн/.test(q))rows=rows.filter(r=>r.weekend)
 if(/днів із тривогами/.test(q))rows=rows.filter(r=>r.active)
 const normalized=q.replace(/початки тривог/g,'тривог').replace(/двох|дві|двома/g,'2').replace(/трьох|три(?![а-яі])/gu,'3')
 const threshold=normalized.match(/(не більше|не менше|рівно|менше|понад|більше) (\d+) (годин|хвилин|тривог)/)
 let test
 if(threshold){
 let [,op,n,unit]=threshold,limit=+n*({годин:3600,хвилин:60,тривог:1}[unit])
 test=r=>{let v=unit==='тривог'?r.x:r.s;return ({'не більше':v<=limit,'не менше':v>=limit,'рівно':v===limit,'менше':v<limit,'понад':v>limit,'більше':v>limit})[op]}
 }else if(/\d+ або більше початків/.test(q))test=r=>r.x>=+q.match(/(\d+) або більше/)[1]
 else if(/не почал|no (new )?alert starts/.test(q))test=r=>!r.x&&(!/вчорашн/.test(q)||r.s>0)
 else if(/не були повністю без|перехідн/.test(q))test=r=>r.active
 else if(/без тривог|не було тривог|alert-free/.test(q))test=r=>!r.active
 else if(/хоча б одна|at least one alert start/.test(q))test=r=>r.x>0
 else return 'clarify'
 if(/поспіль|streak/.test(q)){
 let best=0,n=0
 for(let r of rows){n=test(r)?n+1:0;best=Math.max(best,n)}
 return trailing?(n===rows.length?'coverage_gap':n):best
 }
 const out=rows.filter(test)
 if(/відсоток|percentage/.test(q))return rows.length?out.length*100/rows.length:'undefined_ratio'
 return /дати/.test(q)?out.map(r=>r.date):out.length
}
function hybridAnswer(question,idx){
 const text=question.toLowerCase().replace(/\[clarification: city\]/g,' ').replace(/[?.,!]/g,' ').replace(/\s+/g,' ').trim()
 if(!/днів|\bdays\b|діб|дати |вдвічі|місяцях|list months|ночей|\bnights\b/.test(text))return null
 if(!/тривог|alert|відбоїв/.test(text))return null
 const cities=detectedCities(text)
 const fail={status:'unsupported',text:uk?'Не можу надійно врахувати всі умови. Спробуйте окремо вказати місто, місяць і показник.':'I cannot reliably apply all these conditions. Please specify a city, month and metric.'}
 if(/ночей|\bnights\b|відбоїв|окрема тривога|до \d+ ранку|між тривогами|област/.test(text))return fail
 if(!cities.length)return {field:'city'}
 const shape=text.replace(months,'MONTH').replace(/\b20\d\d\b/g,'YEAR').replace(/[\p{L}’'-]+/gu,w=>detectedCities(w).length?'CITY':w)
 if(!forms.has(shape.replace(/ CITY$/,''))&&!forms.has(shape)){
  if(/скільки днів|how many days|відсоток днів|percentage of days|вдвічі|list months|місяцях|streak of days|серія днів|дати з|назви дати|скільки діб/.test(text))return fail
  return null
 }
 let value
 try{value=interpret(text,null,idx)}catch{return fail}
 if(value==='coverage_gap')return {status:'coverage_gap',text:uk?'Дані не охоплюють увесь запитаний період.':'Data does not cover the entire requested period.'}
 if(typeof value!=='number'&&!Array.isArray(value))return fail
 const fmt=new Intl.NumberFormat(uk?'uk-UA':'en-US',{maximumFractionDigits:2})
 const where=cities.map(c=>CITIES[c][uk?0:1]).join(' / ')
 const when=bounds(text).join(' – ')
 const label=/відсоток|percentage/.test(text)?fmt.format(value)+'%':/на кожні/.test(text)?fmt.format(value):Array.isArray(value)?value.join(', ')||(uk?'Немає збігів':'No matches'):(/місяцях/.test(text)?(uk?'Місяців':'Months'):(uk?'Днів':'Days'))+' — '+fmt.format(value)
 return {status:'answered',text:where+' · '+(/станом на/.test(text)?(uk?'станом на ':'as of ')+bounds(text)[1]:when)+'\n'+label}
}
