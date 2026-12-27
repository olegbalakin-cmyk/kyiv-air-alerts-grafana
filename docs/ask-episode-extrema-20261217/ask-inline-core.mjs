/* Isolated prototype; no production integration. */
export const CITIES={"kyiv":["Київ","Kyiv"],"kharkiv":["Харків","Kharkiv"],"zaporizhzhia":["Запоріжжя","Zaporizhzhia"],"cherkasy":["Черкаси","Cherkasy"],"zhytomyr":["Житомир","Zhytomyr"],"dnipro":["Дніпро","Dnipro"],"khmelnytskyi":["Хмельницький","Khmelnytskyi"],"poltava":["Полтава","Poltava"],"rivne":["Рівне","Rivne"],"sumy":["Суми","Sumy"],"vinnytsia":["Вінниця","Vinnytsia"],"kropyvnytskyi":["Кропивницький","Kropyvnytskyi"],"lviv":["Львів","Lviv"],"chernihiv":["Чернігів","Chernihiv"],"odesa":["Одеса","Odesa"],"kherson":["Херсон","Kherson"],"mykolaiv":["Миколаїв","Mykolaiv"],"lutsk":["Луцьк","Lutsk"],"uzhhorod":["Ужгород","Uzhhorod"],"ivano_frankivsk":["Івано-Франківськ","Ivano-Frankivsk"],"ternopil":["Тернопіль","Ternopil"],"chernivtsi":["Чернівці","Chernivtsi"],"sevastopol":["Севастополь","Sevastopol"]};
export const OPS=["total","compare","rank","extreme_day","last_clear_day","last_clear_weekend","weekday_average","longest_alert","shortest_alert","first_alert","last_alert","unsupported","clarify"];
const METRICS=["count","seconds"];
const DAY=86400000;
function fail(code){throw new Error(code)}

function exactKeys(obj,allowed){if(!obj||typeof obj!=="object"||Array.isArray(obj)||Object.keys(obj).some(k=>!allowed.includes(k)))fail("invalid_plan")}

function series(idx,key,from,to){const c=idx.cities[key],a=dayNum(from),b=dayNum(to),start=dayNum(c.start),end=dayNum(c.end);if(a>b||a<start||b>end)fail("coverage_gap:"+key+":"+c.start+":"+c.end);const rows=[];for(let n=a;n<=b;n++){const count=c.counts[n-start],seconds=c.daily_total_alert_duration_seconds[n-start];if(!Number.isSafeInteger(count)||count<0||typeof seconds!=="number"||!Number.isFinite(seconds)||seconds<0||seconds>90000)fail("unverified_day:"+key+":"+iso(n));rows.push({date:iso(n),weekday:new Date(n*DAY).getUTCDay(),count,seconds})}return rows}

function total(rows){return {count:rows.reduce((a,x)=>a+x.count,0),seconds:rows.reduce((a,x)=>a+x.seconds,0),days:rows.length}}

export function dayNum(s){if(typeof s!=="string"||!/^\d{4}-\d{2}-\d{2}$/.test(s))fail("invalid_date");const n=Date.parse(s+"T00:00:00Z");if(!Number.isFinite(n)||new Date(n).toISOString().slice(0,10)!==s)fail("invalid_date");return n/DAY}

export function iso(n){return new Date(n*DAY).toISOString().slice(0,10)}

export function kyivDate(s){const dt=new Date(s);if(!Number.isFinite(dt.getTime()))fail("invalid_generation");const p=new Intl.DateTimeFormat("en-CA",{timeZone:"Europe/Kyiv",year:"numeric",month:"2-digit",day:"2-digit"}).formatToParts(dt);const a=Object.fromEntries(p.map(x=>[x.type,x.value]));return a.year+"-"+a.month+"-"+a.day}

export function validatePlan(p){if(p?.op==="record")return validateRecord(p);if(p?.op==="clarify"){exactKeys(p,["op","field"]);if(Object.keys(p).length!==2||!CLARIFICATION_FIELDS.includes(p.field))fail("invalid_plan");return p}exactKeys(p,["op","city","metric","from","to","other_city","other_from","other_to","direction","ordinal"]);if(!OPS.includes(p.op))fail("invalid_plan");if(p.op==="unsupported"){if(Object.keys(p).length!==1)fail("invalid_plan");return p}if(EPISODE_OPS.includes(p.op)){exactKeys(p,["op","city"]);if(Object.keys(p).length!==2||!Object.hasOwn(CITIES,p.city))fail("invalid_plan");return p}const rank=p.op==="rank",latest=p.op.startsWith("last_clear"),compare=p.op==="compare",dir=rank||p.op==="extreme_day";const allowed=["op","city",...(latest?["ordinal"]:["metric"]),...(latest?["from","to"]:["from","to"]),...(compare?["other_city","other_from","other_to"]:[]),...(dir?["direction"]:[])];exactKeys(p,allowed);if(!(Object.hasOwn(CITIES,p.city)||(rank&&["all","oblast_centers"].includes(p.city))))fail("invalid_city");if(rank&&!["all","oblast_centers"].includes(p.city))fail("invalid_city");if(latest&&p.ordinal!==undefined&&(!Number.isSafeInteger(p.ordinal)||p.ordinal<1||p.ordinal>100))fail("invalid_ordinal");if(!latest&&!METRICS.includes(p.metric))fail("invalid_metric");const optionalDates=latest||p.op==="weekday_average";if(p.op==="weekday_average"&&((p.from===undefined)!==(p.to===undefined)))fail("invalid_date");if(!optionalDates||p.from!==undefined)dayNum(p.from);if(!optionalDates||p.to!==undefined)dayNum(p.to);if(p.from!==undefined&&p.to!==undefined&&dayNum(p.from)>dayNum(p.to))fail("invalid_range");if(dir&&!["min","max"].includes(p.direction))fail("invalid_direction");if(compare){if(!Object.hasOwn(CITIES,p.other_city))fail("invalid_city");if(dayNum(p.other_from)>dayNum(p.other_to))fail("invalid_range")}return p}

export function validateIndex(idx){const m=idx?.meta;if(idx?.schema!=="verified-historical-daily-start-counts-v1"||m?.timezone!=="Europe/Kyiv"||m.expected_cities!==23||m.verified_count!==23||!Array.isArray(m.verified_cities)||m.verified_cities.length!==23||new Set(m.verified_cities).size!==23||!idx.cities||Object.keys(idx.cities).length!==23)fail("unverified_index");const cutoff=dayNum(kyivDate(m.generated_at))-1;for(const key of Object.keys(CITIES)){const c=idx.cities[key];if(!m.verified_cities.includes(key)||c?.status!=="verified"||!["exact_city","raion_proxy"].includes(c.source_type))fail("unverified_city");const n=dayNum(c.end)-dayNum(c.start)+1;if(n<1||n>5000||dayNum(c.end)>cutoff||!Array.isArray(c.counts)||c.counts.length!==n||!Array.isArray(c.daily_total_alert_duration_seconds)||c.daily_total_alert_duration_seconds.length!==n)fail("invalid_series")}return idx}

export function fromDashboard(d){const a=d?.meta?.publication_authority,i=d?.historical_daily_kpi;if(a?.publication_allowed!==true||a.scope!=="PRODUCTION_NEON_GIT_RELEASE"||a.delivery!=="site-prod-git"||a.branch_id!=="br-bold-mode-b5rub8pq"||a.dst_simulation!==false||a.source_fallback!==false||a.active_status!=="UNKNOWN_UNCERTIFIED"||!/^[a-f0-9]{64}$/.test(a.historical_freshness?.binding_sha256||"")||!/^[a-f0-9]{64}$/.test(a.release_manifest_sha256||"")||a.release_manifest_sha256!==i?.meta?.release_manifest_sha256||i?.meta?.source_ref!=="neon:br-bold-mode-b5rub8pq"||i?.meta?.source_dashboard_generated_at!==d.meta.generated_at)fail("release_mismatch");const keys=d.multicity_meta?.production_city_keys;if(!Array.isArray(keys)||keys.length!==23||new Set(keys).size!==23||keys.some(k=>!Object.hasOwn(CITIES,k)))fail("release_mismatch");return validateIndex(i)}

export function execute(idx,p,derived=null){validatePlan(p);if(p.op==="record")return calendarRecord(idx,p);if(p.op==="clarify")return {op:p.op,field:p.field};if(p.op==="unsupported")return {op:p.op};if(EPISODE_OPS.includes(p.op))return derived?.episode_records||p.op==="first_alert"||p.op==="last_alert"?verifiedEpisodeRecord(idx,p,derived):longestAlert(idx,p,derived);const info=(key,from,to)=>({city:key,scope:idx.cities[key].source_type,from,to,...total(series(idx,key,from,to))});const result={op:p.op,metric:p.metric||null,generatedAt:idx.meta.generated_at,release:idx.meta.release_manifest_sha256||null};if(p.op==="rank"){const keys=Object.keys(CITIES).filter(k=>p.city!=="oblast_centers"||k!=="sevastopol");const rows=keys.map(k=>info(k,p.from,p.to));rows.sort((a,b)=>(p.direction==="min"?1:-1)*(a[p.metric]-b[p.metric])||a.city.localeCompare(b.city));return {...result,from:p.from,to:p.to,direction:p.direction,rows}}const c=idx.cities[p.city];const from=p.from||c.start,to=p.to||c.end,rows=series(idx,p.city,from,to),summary=info(p.city,from,to);if(p.op==="total")return {...result,summary};if(p.op==="compare"){const other=info(p.other_city,p.other_from,p.other_to),delta=summary[p.metric]-other[p.metric];return {...result,summary,other,delta,percent:other[p.metric]===0?null:100*delta/other[p.metric]}}if(p.op==="extreme_day"){const value=(p.direction==="min"?Math.min:Math.max)(...rows.map(r=>r[p.metric]));return {...result,summary,direction:p.direction,value,dates:rows.filter(r=>r[p.metric]===value).map(r=>r.date)}}if(p.op==="last_clear_day"||p.op==="last_clear_weekend"){const clear=r=>r.count===0&&r.seconds===0,ordinal=p.ordinal??1;let dates=[],matches=0;for(let j=rows.length-1;j>=0;j--){if(p.op==="last_clear_day"&&clear(rows[j])){if(++matches===ordinal){dates=[rows[j].date];break}}if(p.op==="last_clear_weekend"&&j>0&&rows[j].weekday===0&&rows[j-1].weekday===6&&clear(rows[j])&&clear(rows[j-1])){if(++matches===ordinal){dates=[rows[j-1].date,rows[j].date];break}}}return {...result,summary,dates,ordinal,matches}}if(p.op==="weekday_average"){const groups=Array.from({length:7},(_,weekday)=>{const a=rows.filter(r=>r.weekday===weekday);return {weekday,days:a.length,value:a.length?total(a)[p.metric]/a.length:null}});return {...result,summary,groups,allHistory:p.from===undefined&&p.to===undefined}}fail("unsupported")}


// Same-release monthly extrema are full completed episode durations, assigned
// to the month of START. Never equate a daily union duration with one alert.
// The daily index deliberately excludes an initial partial observation day.
// A boundary month's maximum can bound, but not identify, the maximum
// inside the verified subset. No guessing a date or truncating an episode.
export function longestAlert(idx,p,derived){
 const c=idx.cities[p.city],a=derived?.meta?.publication_authority,m=derived?.explorations?.meta,city=derived?.explorations?.cities?.[p.city];
 const verified=idx.meta.release_manifest_sha256;
 if(!a||a.publication_allowed!==true||a.scope!=="PRODUCTION_NEON_GIT_RELEASE"||a.delivery!=="site-prod-git"||a.branch_id!=="br-bold-mode-b5rub8pq"||a.active_status!=="UNKNOWN_UNCERTIFIED"||a.dst_simulation!==false||a.source_fallback!==false||!verified||a.release_manifest_sha256!==verified||m?.timezone!=="Europe/Kyiv"||m.city_count!==23||!city||city.source_type!==c.source_type||city.analysis_end!==c.end||!Array.isArray(city.monthly))fail("episode_source_unverified");
 const first=dayNum(c.start),end=dayNum(c.end),observed=dayNum(city.coverage_start);
 if(observed!==first&&observed!==first-1)fail("episode_source_unverified");
 const groups=new Map();
 for(const x of series(idx,p.city,c.start,c.end)){
  const key=x.date.slice(0,7),g=groups.get(key)||{days:0,count:0,seconds:0};
  g.days++;g.count+=x.count;g.seconds+=x.seconds;groups.set(key,g);
 }
 const rows=new Map();
 for(const row of city.monthly){
  if(!/^\d{4}-\d{2}$/.test(row.month)||rows.has(row.month))fail("episode_source_unverified");
  rows.set(row.month,row);
 }
 const extra=iso(observed).slice(0,7),firstMonth=c.start.slice(0,7),allowed=new Set(groups.keys());
 if(observed<first&&extra!==firstMonth)allowed.add(extra);
 if(rows.size!==allowed.size||[...rows.keys()].some(k=>!allowed.has(k)))fail("episode_source_unverified");
 const confirmed=[],bounds=[], shortest=p.op==="shortest_alert";
 let unavailable=false;
 for(const [key,g] of groups){
  const row=rows.get(key);if(!row)fail("episode_source_unverified");
  const mixed=observed<first&&key===firstMonth&&extra===firstMonth;
  if(!Number.isSafeInteger(row.days_covered)||!Number.isSafeInteger(row.alerts_started)||row.alerts_started<0||typeof row.alert_hours!=="number"||!Number.isFinite(row.alert_hours)||row.alert_hours<0)fail("episode_source_unverified");
  if(row.days_covered!==g.days+(mixed?1:0)||(!mixed&&row.alerts_started!==g.count)||(mixed&&row.alerts_started<g.count))fail("episode_source_unverified");
  if(!mixed&&Math.abs(row.alert_hours*3600-g.seconds)>2)fail("episode_source_unverified");
  const maximum=row.longest_alert_min;
  if(maximum!==row.max_duration_min||((row.alerts_started===0)!==(maximum===null))||(maximum!==null&&(typeof maximum!=="number"||!Number.isFinite(maximum)||maximum<=0)))fail("episode_source_unverified");
  let v=maximum;
  if(shortest){
   if(!Object.hasOwn(row,"shortest_alert_seconds")||!Object.hasOwn(row,"completed_positive_alerts")){unavailable=true;continue}
   const minimum=row.shortest_alert_seconds;
   if(!Number.isSafeInteger(row.completed_positive_alerts)||row.completed_positive_alerts!==row.alerts_started)fail("episode_source_unverified");
   if(((row.alerts_started===0)!==(minimum===null))||(minimum!==null&&(typeof minimum!=="number"||!Number.isFinite(minimum)||minimum<=0||minimum>maximum*60+0.031)))fail("episode_source_unverified");
   v=minimum===null?null:minimum/60;
  }
  // A positive maximum in an initial month with extra starts cannot be
  // assigned to the verified subset unless a later confirmed record dominates.
  if(mixed&&row.alerts_started!==g.count){if(g.count>0&&v!==null)bounds.push({month:key,value:v});continue}
  if(v!==null)confirmed.push({month:key,value:v});
 }
 const value=unavailable?null:confirmed.length?(shortest?Math.min:Math.max)(...confirmed.map(r=>r.value)):null;
 const uncertain=unavailable||bounds.some(r=>value===null||(shortest?r.value<value:r.value>value));
 return {op:p.op,summary:{city:p.city,scope:c.source_type,from:c.start,to:c.end},generatedAt:idx.meta.generated_at,release:verified,value,...(shortest?{unavailable}:{}),months:confirmed.filter(r=>r.value===value).map(r=>r.month),uncertain,bounds,confirmedFrom:bounds.length&&uncertain?iso(dayNum(firstMonth+"-01")+new Date(Date.UTC(+firstMonth.slice(0,4),+firstMonth.slice(5,7),0)).getUTCDate()):c.start};
}

/* Deterministic bilingual prose; no additional inference. */
const LOC_UK={kyiv:"Києві",kharkiv:"Харкові",zaporizhzhia:"Запоріжжі",cherkasy:"Черкасах",zhytomyr:"Житомирі",dnipro:"Дніпрі",khmelnytskyi:"Хмельницькому",poltava:"Полтаві",rivne:"Рівному",sumy:"Сумах",vinnytsia:"Вінниці",kropyvnytskyi:"Кропивницькому",lviv:"Львові",chernihiv:"Чернігові",odesa:"Одесі",kherson:"Херсоні",mykolaiv:"Миколаєві",lutsk:"Луцьку",uzhhorod:"Ужгороді",ivano_frankivsk:"Івано-Франківську",ternopil:"Тернополі",chernivtsi:"Чернівцях",sevastopol:"Севастополі"};
const MONTH_GEN_UK=["січня","лютого","березня","квітня","травня","червня","липня","серпня","вересня","жовтня","листопада","грудня"];
const MONTH_LOC_UK=["січні","лютому","березні","квітні","травні","червні","липні","серпні","вересні","жовтні","листопаді","грудні"];
const MONTH_EN=["January","February","March","April","May","June","July","August","September","October","November","December"];
function dateParts(s){dayNum(s);return s.split("-").map(Number)}
function capital(s){return s[0].toUpperCase()+s.slice(1)}
function pluralUK(n,forms){if(!Number.isInteger(n))return forms[1];const a=Math.abs(n)%100,b=a%10;return a>=11&&a<=14?forms[2]:b===1?forms[0]:b>=2&&b<=4?forms[1]:forms[2]}
function numberText(n,uk,dec=0){return new Intl.NumberFormat(uk?"uk-UA":"en-GB",{maximumFractionDigits:dec,useGrouping:true}).format(n)}
export function readableDate(s,lang="uk"){const [y,m,d]=dateParts(s);return lang==="en"?d+" "+MONTH_EN[m-1]+" "+y:d+" "+MONTH_GEN_UK[m-1]+" "+y+" року"}
function readableRange(from,to,uk){if(from===to)return readableDate(from,uk?"uk":"en");const [a,m,d]=dateParts(from),[b,n,e]=dateParts(to);if(a===b&&m===n)return uk?d+"–"+e+" "+MONTH_GEN_UK[m-1]+" "+a+" року":d+"–"+e+" "+MONTH_EN[m-1]+" "+a;if(a===b)return uk?d+" "+MONTH_GEN_UK[m-1]+" – "+e+" "+MONTH_GEN_UK[n-1]+" "+a+" року":d+" "+MONTH_EN[m-1]+" – "+e+" "+MONTH_EN[n-1]+" "+a;return readableDate(from,uk?"uk":"en")+" – "+readableDate(to,uk?"uk":"en")}
function periodPhrase(s,uk){const [y,m,d]=dateParts(s.from),[z,n,e]=dateParts(s.to);const last=new Date(Date.UTC(z,n,0)).getUTCDate();if(y===z&&m===1&&d===1&&n===12&&e===31)return uk?"у "+y+" році":"in "+y;if(y===z&&m===n&&d===1&&e===last)return uk?"у "+MONTH_LOC_UK[m-1]+" "+y+" року":"in "+MONTH_EN[m-1]+" "+y;if(s.from===s.to)return uk?readableDate(s.from):"on "+readableDate(s.from,"en");if(y===z&&m===n)return uk?"з "+d+" до "+e+" "+MONTH_GEN_UK[m-1]+" "+y+" року":"from "+d+" to "+e+" "+MONTH_EN[m-1]+" "+y;return uk?"за період "+readableRange(s.from,s.to,true):"from "+readableDate(s.from,"en")+" to "+readableDate(s.to,"en")}
function loc(city,uk){if(!uk)return "in "+CITIES[city][1];const name=LOC_UK[city];return (/^[АЕЄИІЇОУЮЯ]/u.test(name)?"в ":"у ")+name}
function cityLabel(s,uk){return CITIES[s.city][uk?0:1]+(s.scope==="raion_proxy"?(uk?" (дані району)":" (district data)"):"")+(s.city==="sevastopol"?(uk?" (сигнали окупаційної адміністрації)":" (occupation administration signals)"):"")}
function countNoun(n,uk){return numberText(n,uk,2)+(uk?" "+pluralUK(n,["початок тривоги","початки тривог","початків тривог"]):n===1?" alert start":" alert starts")}
function startSentence(n,uk){if(!uk)return n===0?"no air raid alerts started.":numberText(n,false)+(n===1?" air raid alert started.":" air raid alerts started.");if(!n)return "не почалося жодної повітряної тривоги.";return (n%10===1&&n%100!==11?"почалася ":"почалося ")+numberText(n,true)+" "+pluralUK(n,["повітряна тривога","повітряні тривоги","повітряних тривог"])+"."}
function durationText(seconds,uk,long=true,acc=false){const s=Math.abs(seconds);if(s>0&&s<0.5)return uk?"менше секунди":"less than a second";const unit=(n,short,forms,en)=>numberText(n,uk)+(uk?(long?" "+pluralUK(n,forms):" "+short):(long?" "+en+(n===1?"":"s"):" "+short));if(s>0&&s<60)return unit(Math.max(1,Math.round(s)),uk?"с":"s",[acc?"секунду":"секунда","секунди","секунд"],"second");const minutes=Math.round(s/60),h=Math.floor(minutes/60),m=minutes%60;const parts=[];if(h)parts.push(unit(h,uk?"год":"h",[acc?"годину":"година","години","годин"],"hour"));if(m||!h)parts.push(unit(m,uk?"хв":"min",[acc?"хвилину":"хвилина","хвилини","хвилин"],"minute"));return parts.join(" ")}
function valueText(n,metric,uk,long=false,acc=false){return metric==="seconds"?durationText(n,uk,long,acc):countNoun(n,uk)}
function metricName(metric,uk){return metric==="seconds"?(uk?"час під тривогою":"time under alert"):(uk?"кількість початків тривог":"number of alert starts")}
function kyivMidnightUTC(s){const nominal=dayNum(s)*DAY;const fmt=new Intl.DateTimeFormat("en-GB",{timeZone:"Europe/Kyiv",timeZoneName:"shortOffset",year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit"});let guess=nominal;for(let i=0;i<3;i++){const tz=fmt.formatToParts(new Date(guess)).find(p=>p.type==="timeZoneName")?.value||"";const m=/^GMT([+-])(\d{1,2})(?::(\d{2}))?$/.exec(tz);if(tz==="GMT")return nominal;if(!m)return null;guess=nominal-(m[1]==="-"?-1:1)*(Number(m[2])*60+Number(m[3]||0))*60000}return guess}
export function elapsedPeriodSeconds(from,to){const a=kyivMidnightUTC(from),b=kyivMidnightUTC(iso(dayNum(to)+1));return a===null||b===null||b<=a?null:(b-a)/1000}
function contextTime(s,uk){if(s.seconds<=0)return "";const elapsed=elapsedPeriodSeconds(s.from,s.to),parts=[];if(s.seconds>=48*3600)parts.push(uk?numberText(s.seconds/86400,true,1)+" "+pluralUK(Math.round(s.seconds/86400*10)/10,["доба","доби","діб"])+" (по 24 години)":numberText(s.seconds/86400,false,1)+" 24-hour days");if(elapsed&&s.seconds<=elapsed)parts.push(numberText(100*s.seconds/elapsed,uk,1)+"% "+(uk?"усього часу за цей період":"of the time in this period"));return parts.length?(uk?" Це приблизно ":" That is approximately ")+parts.join(uk?", або ":", or ")+".":""}
export function formatSource(generatedAt,lang="uk"){const uk=lang!=="en",d=new Date(generatedAt);if(!Number.isFinite(d.getTime()))return "";const date=readableDate(kyivDate(d),lang),time=new Intl.DateTimeFormat(uk?"uk-UA":"en-GB",{timeZone:"Europe/Kyiv",hour:"2-digit",minute:"2-digit",hourCycle:"h23"}).format(d);return (uk?"Дані сформовано ":"Data generated on ")+date+", "+time+(uk?" за Києвом.":" Kyiv time.")}
function scopeNotes(rows,uk){const unique=[...new Map(rows.map(s=>[s.city,s])).values()],district=unique.filter(s=>s.scope==="raion_proxy").map(s=>CITIES[s.city][uk?0:1]);const notes=[];if(district.length)notes.push((uk?"Використано дані району: ":"District-level data used for: ")+district.join(", ")+".");if(unique.some(s=>s.city==="sevastopol"))notes.push(uk?"Севастополь: сигнали окупаційної адміністрації.":"Sevastopol: signals reported by the occupation administration.");return notes.join(" ")}
export function formatDataError(error,lang="uk"){const uk=lang!=="en",m=/^coverage_gap:([^:]+):([^:]+):([^:]+)$/.exec(String(error?.message||error));if(m&&Object.hasOwn(CITIES,m[1]))return (uk?"Немає повного покриття обраного періоду. Доступна історія ":"The data do not cover the full requested period. Available history ")+loc(m[1],uk)+": "+readableRange(m[2],m[3],uk)+".";return uk?"Не вдалося підтвердити результат. Перевірте місто, період і показник.":"Unable to verify the result. Check the city, dates and metric."}
// Verified episode records are generated from the same closed display intervals
// as the historical index. Retain the prior max/min fallback for older releases.
export const EPISODE_OPS=Object.freeze(['shortest_alert','longest_alert','first_alert','last_alert']);
function verifiedEpisodeRecord(idx,p,derived){
 const c=idx.cities[p.city],r=derived?.episode_records,m=r?.meta,row=r?.cities?.[p.city],a=derived?.meta?.publication_authority,verified=idx.meta.release_manifest_sha256;
 const base={op:p.op,summary:{city:p.city,scope:c.source_type,from:c.start,to:c.end},generatedAt:idx.meta.generated_at,release:verified,verifiedEpisode:true};
 if(!r)return {...base,unavailable:true,uncertain:true,record:null};
 if(!a||a.publication_allowed!==true||a.scope!=='PRODUCTION_NEON_GIT_RELEASE'||a.delivery!=='site-prod-git'||a.branch_id!=='br-bold-mode-b5rub8pq'||a.active_status!=='UNKNOWN_UNCERTIFIED'||a.dst_simulation!==false||a.source_fallback!==false||!verified||a.release_manifest_sha256!==verified||m?.schema!=='verified-completed-episode-records-v1'||m.timezone!=='Europe/Kyiv'||m.city_count!==23||m.source_ref!==idx.meta.source_ref||m.source_dashboard_generated_at!==idx.meta.source_dashboard_generated_at||Object.keys(r.cities??{}).length!==23||Object.keys(CITIES).some(k=>!Object.hasOwn(r.cities,k))||!row||row.from!==c.start||row.to!==c.end||row.source_type!==c.source_type)fail('episode_source_unverified');
 const days=series(idx,p.city,c.start,c.end),count=days.reduce((s,d)=>s+d.count,0),positive=days.filter(d=>d.count>0),daySet=new Set(positive.map(d=>d.date));
 if(!Number.isSafeInteger(row.completed_count)||row.completed_count!==count)fail('episode_source_unverified');
 const names=['shortest','longest','first','last'];
 if(count===0){if(names.some(k=>row[k]!==null))fail('episode_source_unverified');return {...base,record:null,uncertain:false}}
 const number=v=>typeof v==='number'&&Number.isFinite(v)&&v>0;
 function extreme(v){if(!v||!number(v.duration_seconds)||!Number.isSafeInteger(v.tie_count)||v.tie_count<1||v.tie_count>count||!Array.isArray(v.dates)||!v.dates.length||v.dates.length>v.tie_count||v.dates.some(d=>!daySet.has(d))||new Set(v.dates).size!==v.dates.length||v.dates.some((d,i)=>i>0&&d<=v.dates[i-1])||v.tie_count>v.dates.reduce((s,d)=>s+c.counts[dayNum(d)-dayNum(c.start)],0))fail('episode_source_unverified');return v}
 function event(v,expected){const start=Date.parse(v?.start_utc),end=Date.parse(v?.end_utc);if(!v||!number(v.duration_seconds)||!Number.isFinite(start)||!Number.isFinite(end)||end<=start||Math.abs((end-start)/1000-v.duration_seconds)>0.001||kyivDate(start)!==expected)fail('episode_source_unverified');return v}
 const shortest=extreme(row.shortest),longest=extreme(row.longest),first=event(row.first,positive[0].date),last=event(row.last,positive.at(-1).date);
 if(shortest.duration_seconds>longest.duration_seconds||[first,last].some(v=>v.duration_seconds<shortest.duration_seconds||v.duration_seconds>longest.duration_seconds)||Date.parse(first.start_utc)>Date.parse(last.start_utc))fail('episode_source_unverified');
 const value=({shortest_alert:shortest,longest_alert:longest,first_alert:first,last_alert:last})[p.op];
 return {...base,record:value,uncertain:false};
}
function exactEpisodeDuration(seconds,uk){
 if(seconds<0.5)return uk?'менше секунди':'less than a second';
 const rounded=Math.round(seconds),h=Math.floor(rounded/3600),m=Math.floor((rounded%3600)/60),s=rounded%60;
 const part=(n,f,en)=>numberText(n,uk)+' '+(uk?pluralUK(n,f):en+(n===1?'':'s'));
 const out=[];if(h)out.push(part(h,['годину','години','годин'],'hour'));if(m)out.push(part(m,['хвилину','хвилини','хвилин'],'minute'));if(s||!out.length)out.push(part(s,['секунду','секунди','секунд'],'second'));
 return (Math.abs(seconds-rounded)>0.000001?(uk?'приблизно ':'about '):'')+out.join(' ');
}
function episodeRecordText(r,uk){
 const s=r.summary,range=readableRange(s.from,s.to,uk),v=r.record,lang=uk?'uk':'en';
 let out;
 if(r.unavailable)out=uk?'У цьому наборі даних ще немає верифікованих записів про окремі завершені тривоги.':'Verified individual completed-alert records are not yet available in this data release.';
 else if(!v)out=uk?'У верифікованому періоді не зафіксовано початків завершених тривог '+loc(s.city,uk)+'.':'No completed alerts started within the verified period '+loc(s.city,uk)+'.';
 else if(r.op==='first_alert'||r.op==='last_alert'){
  const first=r.op==='first_alert',date=readableDate(kyivDate(v.start_utc),lang),clock=new Intl.DateTimeFormat(uk?'uk-UA':'en-GB',{timeZone:'Europe/Kyiv',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'}).format(new Date(v.start_utc));
  out=uk?(first?'Перша':'Остання')+' завершена повітряна тривога '+loc(s.city,uk)+' у верифікованій історії почалася '+date+' о '+clock+' (за Києвом) і тривала '+exactEpisodeDuration(v.duration_seconds,uk)+'.':(first?'The first':'The last')+' completed air raid alert '+loc(s.city,uk)+' in verified history started on '+date+' at '+clock+' Kyiv time and lasted '+exactEpisodeDuration(v.duration_seconds,uk)+'.';
 }else{
  const shortest=r.op==='shortest_alert',dates=v.dates.slice(0,5).map(d=>readableDate(d,lang)).join('; ');
  out=uk?(shortest?'Найкоротша':'Найдовша')+' завершена повітряна тривога '+loc(s.city,uk)+' тривала '+exactEpisodeDuration(v.duration_seconds,uk)+'.':(shortest?'The shortest':'The longest')+' completed air raid alert '+loc(s.city,uk)+' lasted '+exactEpisodeDuration(v.duration_seconds,uk)+'.';
  out+=' '+(uk?'Кількість епізодів із такою тривалістю: ':'Completed alerts with this duration: ')+v.tie_count+'. '+(uk?'Дата початку: ':'Start date(s): ')+dates+(v.dates.length>5?(uk?' та ще '+(v.dates.length-5)+' дат':' and '+(v.dates.length-5)+' more dates'):'')+'.';
 }
 out+='\n\n'+(uk?'Верифікована історія: ':'Verified history: ')+range+'. '+(uk?'Лише завершені епізоди, що почалися в межах повних верифікованих діб; це не інформація про поточну тривогу.':'Completed episodes starting within fully verified local days only; not a current alert status.');
 const notes=scopeNotes([s],uk);if(notes)out+='\n\n'+notes;return out;
}

export function formatResult(r,lang="uk",includeSource=true){
 if(r.verifiedEpisode){const out=episodeRecordText(r,lang!=="en"),source=includeSource?formatSource(r.generatedAt,lang):"";return out+(source?"\n\n"+source:"")}
 const uk=lang!=="en",metric=r.metric,metricTitle=metricName(metric,uk),n=n=>numberText(n,uk,1),val=(v,long=false,acc=false)=>valueText(v,metric,uk,long,acc);
 if(r.op==="record")return recordText(r,uk,includeSource);if(r.op==="clarify")return formatClarification(r.field,lang);if(r.op==="unsupported")return uk?"Поки що не можу відповісти на це запитання. Уточніть місто та показник (кількість тривог або час під тривогою). Якщо важливий конкретний період, зазначте його.":"I cannot answer this question yet. Specify the city and metric (alert count or time under alert). Include a period if you need a specific range.";
 let out="",notes="";
 if(r.op==="total"){
  const s=r.summary,lead=capital(periodPhrase(s,uk))+" "+loc(s.city,uk);
  const starts=startSentence(s.count,uk),time=(uk?"Загальний час під тривогою становив ":"Total time under alert was ")+durationText(s.seconds,uk,true)+".";
  if(metric==="seconds")out=lead+(uk?" загальний час під тривогою становив ":", total time under alert was ")+durationText(s.seconds,uk,true)+". "+capital(starts);
  else out=lead+(uk?" ":", ")+starts+" "+time;
  if(s.count===0&&s.seconds>0)out+=" "+(uk?"Тривога з попереднього періоду ще тривала.":"An alert carried over from before the period.");
  out+=contextTime(s,uk);notes=scopeNotes([s],uk);
 }else if(r.op==="compare"){
  const a=r.summary,b=r.other,w=r.delta>=0?a:b,l=r.delta>=0?b:a,equal=r.delta===0,sameDates=a.from===b.from&&a.to===b.to,sameCity=a.city===b.city;
  const item=s=>cityLabel(s,uk)+(sameDates?"":" ("+readableRange(s.from,s.to,uk)+")")+": "+val(s[metric])+".";
  const diff=val(Math.abs(r.delta),true,true),base=l[metric],pct=base>0?100*Math.abs(r.delta)/base:null;
  const more=uk?(metric==="seconds"?"приблизно на ":"на ")+diff+(pct!==null&&Number.isFinite(pct)?" (на "+n(pct)+"% більше)":""):(metric==="seconds"?"about ":"")+diff+" more"+(pct!==null&&Number.isFinite(pct)?" ("+n(pct)+"% more)":"");
  if(equal)out=(sameDates?capital(periodPhrase(a,uk))+(uk?" ":", "):"")+(uk?"показник однаковий: "+val(a[metric],true)+".":"the "+metricTitle+" was the same: "+val(a[metric],true)+".");
  else if(sameDates&&!sameCity)out=capital(periodPhrase(a,uk))+(uk?(metric==="seconds"?" більше часу під тривогою було ":" більше початків тривог було ")+loc(w.city,true)+", ніж "+loc(l.city,true)+": "+more+".":", "+metricTitle+" was higher "+loc(w.city,false)+" than "+loc(l.city,false)+": "+more+".");
  else if(sameCity)out=capital(periodPhrase(w,uk))+" "+loc(w.city,uk)+(uk?(metric==="seconds"?" було більше часу під тривогою, ніж ":" почалося більше тривог, ніж ")+periodPhrase(l,true)+": "+more+".":", the "+metricTitle+" was higher than "+periodPhrase(l,false)+": "+more+".");
  else out=(uk?"Вищий показник ("+metricTitle+"): ":"Higher "+metricTitle+": ")+cityLabel(w,uk)+" ("+readableRange(w.from,w.to,uk)+"), "+more+(uk?", ніж у другому місті.":" than the other city.");
  out=capital(out)+"\n\n"+[w,l].map(item).join("\n");
 }else if(r.op==="rank"){
  const rows=r.rows,best=rows[0][metric],tied=rows.filter(s=>s[metric]===best),scope=rows.length===22?(uk?"22 обласних центрів":"22 tracked regional capitals"):(uk?"23 міст":"23 tracked cities");
  const superlative=r.direction==="min"?(metric==="seconds"?(uk?"найменше часу під тривогою":"the least time under alert"):(uk?"найменше початків тривог":"the fewest alert starts")):(metric==="seconds"?(uk?"найбільше часу під тривогою":"the most time under alert"):(uk?"найбільше початків тривог":"the most alert starts"));
  out=capital(periodPhrase(r,uk))+(uk?" серед "+scope+" "+superlative+" зафіксовано ":" among "+scope+", "+superlative+" was recorded in ")+(uk?tied.map(s=>loc(s.city,true)).join(", "):tied.map(s=>cityLabel(s,false)).join(", "))+": "+val(best,true)+".";
  let rank=0,previous=null;out+="\n\n"+rows.map((s,i)=>{if(i===0||s[metric]!==previous)rank=i+1;previous=s[metric];return rank+". "+cityLabel(s,uk)+": "+val(s[metric])}).join("\n");
 }else if(r.op==="shortest_alert"){
  const s=r.summary,range=readableRange(s.from,s.to,uk),months=r.months.map(m=>{const [y,n]=m.split("-").map(Number);return uk?MONTH_LOC_UK[n-1]+" "+y+" року":MONTH_EN[n-1]+" "+y}).join(", ");
  if(r.unavailable)out=uk?"У доступних помісячних даних ще немає мінімальної тривалості окремих завершених тривог "+loc(s.city,uk)+". Визначити найкоротшу тривогу з добових сум або середніх неможливо.":"The available monthly data do not yet contain the minimum duration of individual completed alerts "+loc(s.city,false)+". The shortest alert cannot be determined from daily totals or averages.";
  else if(r.uncertain){out=uk?"Не можу підтвердити найкоротшу тривогу за всю верифіковану історію: початковий неповний місяць містить епізоди за межами покриття.":"The shortest alert across all verified history cannot be confirmed: the initial partial month includes alerts outside coverage.";if(r.value!==null)out+=" "+(uk?"Найкоротша підтверджена тривога "+loc(s.city,uk)+" за період "+readableRange(r.confirmedFrom,s.to,true)+" тривала приблизно "+durationText(r.value*60,true,true,true)+".":"The shortest verified alert "+loc(s.city,false)+" from "+readableRange(r.confirmedFrom,s.to,false)+" lasted about "+durationText(r.value*60,false,true)+".");}
  else if(r.value===null)out=uk?"За верифікований період "+range+" "+loc(s.city,uk)+" не зафіксовано початків завершених тривог.":"No completed alerts starting within the verified period "+range+" were recorded "+loc(s.city,false)+".";
  else out=(uk?"Найкоротша завершена повітряна тривога "+loc(s.city,true)+" тривала приблизно "+durationText(r.value*60,true,true,true)+". Таку тривалість зафіксовано у ":"The shortest completed air raid alert "+loc(s.city,false)+" lasted about "+durationText(r.value*60,false,true)+". This duration was recorded in ")+months+".";
  out+="\n\n"+(uk?"Верифікована історія: ":"Verified history: ")+range+". "+(uk?"Точні дати у помісячних даних відсутні.":"Exact dates are not available in the monthly data.");notes=scopeNotes([s],uk);
 }else if(r.op==="longest_alert"){
  const s=r.summary,range=readableRange(s.from,s.to,uk),months=r.months.map(m=>{const [y,n]=m.split("-").map(Number);return uk?MONTH_LOC_UK[n-1]+" "+y+" року":MONTH_EN[n-1]+" "+y}).join(uk?", ":", ");
  if(r.uncertain){
   out=uk?"Не можу підтвердити рекорд за всю верифіковану історію: початковий неповний місяць містить також епізоди за межами покриття.":"The all-time record cannot be verified because the first partial month includes alerts outside verified coverage.";
   if(r.value!==null)out+=" "+(uk?"Найдовша підтверджена тривога "+loc(s.city,uk)+" за період "+readableRange(r.confirmedFrom,s.to,true)+" тривала приблизно "+durationText(r.value*60,true,true,true)+".":"The longest verified alert "+loc(s.city,false)+" from "+readableRange(r.confirmedFrom,s.to,false)+" lasted about "+durationText(r.value*60,false,true)+".");
  }else if(r.value===null){out=uk?"За верифікований період "+range+" "+loc(s.city,uk)+" не зафіксовано початків завершених тривог.":"No completed alerts starting within the verified period "+range+" were recorded "+loc(s.city,false)+"."}
  else out=uk?"Найдовша повітряна тривога "+loc(s.city,true)+" тривала приблизно "+durationText(r.value*60,true,true,true)+". Її початок припав на "+(months.length?months:"")+".":"The longest air raid alert "+loc(s.city,false)+" lasted about "+durationText(r.value*60,false,true)+". It started in "+months+".";
  // Use a month label, not a fictional exact day. Tied months remain explicit.
  if(!r.uncertain&&r.value!==null&&uk)out=out.replace("Її початок припав на "+months+".",(r.months.length>1?"Таку тривалість зафіксовано у ":"Тривогу зафіксовано у ")+months+".");
  out+="\n\n"+(uk?"Верифікована історія: ":"Verified history: ")+range+". "+(uk?"Використано повну тривалість завершених епізодів, за місяцем їх початку. Точні дати у помісячних даних відсутні.":"Uses full completed episode durations, assigned to their starting month. Exact dates are not available in the monthly data.");
  notes=scopeNotes([s],uk);
 }else if(r.op==="extreme_day"){
  const s=r.summary,which=r.direction==="min"?(uk?"найменший":"lowest"):(uk?"найбільший":"highest");
  out=capital(periodPhrase(s,uk))+" "+loc(s.city,uk)+(uk?" "+which+" добовий показник ("+metricTitle+") становив ":" the "+which+" daily "+metricTitle+" was ")+val(r.value,true)+".\n\n"+(uk?(r.dates.length===1?"Дата: ":"Дати з таким самим показником: "):(r.dates.length===1?"Date: ":"Dates with this value: "))+r.dates.map(d=>readableDate(d,lang)).join("; ")+".";
  notes=scopeNotes([s],uk);
 }else if(r.op==="last_clear_day"||r.op==="last_clear_weekend"){
  const s=r.summary,weekend=r.op==="last_clear_weekend",range=readableRange(s.from,s.to,uk),n=r.ordinal??1;
  const enSuffix=n%100>=11&&n%100<=13?"th":({1:"st",2:"nd",3:"rd"}[n%10]||"th");
  const title=uk?(n===1?(weekend?"Останні вихідні":"Останній день"):n===2?(weekend?"Передостанні вихідні":"Передостанній день"):(weekend?"Вихідні, "+n+"-ті з кінця":"День, "+n+"-й з кінця")):(n===1?"The latest":n===2?"The second-to-last":"The "+n+enSuffix+" most recent")+" completely alert-free "+(weekend?"weekend":"day");
  if(r.dates.length)out=uk?title+" зовсім без тривог "+loc(s.city,true)+(weekend?" були ":" був ")+readableRange(r.dates[0],r.dates.at(-1),true)+". "+(weekend?"Протягом обох діб":"Протягом цієї доби")+" не почалося жодної тривоги, і час під тривогою становив 0 хвилин.":title+" "+loc(s.city,false)+" was "+readableRange(r.dates[0],r.dates.at(-1),false)+". "+(weekend?"Across both days":"Throughout that day")+", no alerts started and no time was spent under alert.";
  else if(n===1)out=uk?"У доступній історії "+loc(s.city,true)+" не знайдено "+(weekend?"жодних повністю вільних від тривог вихідних.":"жодної повністю вільної від тривог доби."):"No completely alert-free "+(weekend?"weekend":"day")+" was found "+loc(s.city,false)+" in the available history.";
  else out=uk?"У перевіреному періоді "+loc(s.city,true)+" знайдено лише "+r.matches+" "+(weekend?pluralUK(r.matches,["повністю вільні від тривог вихідні","повністю вільних від тривог вихідних","повністю вільних від тривог вихідних"]):pluralUK(r.matches,["повністю вільну від тривог добу","повністю вільні від тривог доби","повністю вільних від тривог діб"]))+". Запитану позицію ("+n+" з кінця) визначити неможливо.":"Only "+r.matches+" completely alert-free "+(weekend?"weekend":"day")+(r.matches===1?"":"s")+" were found "+loc(s.city,false)+". The requested rank ("+n+" from the end) is unavailable.";
  out+="\n\n"+(uk?"Перевірений період: ":"Period checked: ")+range+".";notes=scopeNotes([s],uk);
 }else if(r.op==="weekday_average"){
  const s=r.summary,days=uk?["Неділя","Понеділок","Вівторок","Середа","Четвер","П’ятниця","Субота"]:["Sunday","Monday","Tuesday","Wednesday","Thursday","Friday","Saturday"];
  const eligible=r.groups.filter(g=>g.value!==null);const best=Math.max(...eligible.map(g=>g.value)),worst=Math.min(...eligible.map(g=>g.value)),leaders=eligible.filter(g=>g.value===best).map(g=>days[g.weekday]),lowest=eligible.filter(g=>g.value===worst).map(g=>days[g.weekday]);
  const period=r.allHistory?(uk?"За всю доступну історію ("+readableRange(s.from,s.to,true)+")":"Across the full available history ("+readableRange(s.from,s.to,false)+")"):capital(periodPhrase(s,uk));
  out=period+" "+loc(s.city,uk)+(uk?" найвищий середній показник ("+metricTitle+") припадав на такі дні тижня: ":" the highest average "+metricTitle+" occurred on: ")+leaders.join(", ")+".";
  out+="\n"+(uk?"Найнижчий середній показник: ":"Lowest average: ")+lowest.join(", ")+".";
  out+="\n\n"+[1,2,3,4,5,6,0].map(i=>{const g=r.groups[i];return days[i]+": "+(g.value===null?(uk?"немає даних":"no observations"):val(g.value)+" ("+numberText(g.days,uk)+" "+(uk?pluralUK(g.days,["доба","доби","діб"]):g.days===1?"day":"days")+")")}).join("\n");notes=scopeNotes([s],uk);
 }else fail("unsupported");
 if(notes)out+="\n\n"+notes;
 if(includeSource){const source=formatSource(r.generatedAt,lang);if(source)out+="\n\n"+source}
 return out
}


// Explicit ordinal cues are independently interpreted. This is intentionally
// bounded to historical alert-free days/weekends, not arbitrary event ranks.
// null = no recognized ordinal; 0 = unsupported/ambiguous ordinal.
export function clearOrdinalHint(question){
 const q=normalizeQueryHints(question).toLowerCase();
 const clear=/(?:без\s+(?:жодн\p{L}+\s+)?(?:повітрян\p{L}+\s+)?тривог\p{L}*|\balert[- ]free\b|\b(?:without|no|zero)\s+(?:any\s+)?(?:air[- ]raid\s+)?alerts?\b)/u;
 if(!clear.test(q))return null;
 const choices=new Set(),add=n=>choices.add(n>=1&&n<=100?n:0);
 if(/(?<![\p{L}])(?:позапередостанн\p{L}*|third[- ]to[- ]last|third[- ]last)(?![\p{L}])/u.test(q))add(3);
 if(/(?<![\p{L}])(?:передостанн\p{L}*|penultimate|second[- ]to[- ]last|second[- ]last|next[- ]to[- ]last)(?![\p{L}])/u.test(q))add(2);
 const reverse=/(?<![\p{L}])(?:з\s+кінця|від\s+кінця|з\s+останнього|від\s+останнього|from\s+(?:the\s+)?end|from\s+(?:the\s+)?last|most\s+recent|latest|to[- ]last|[- ]last)(?![\p{L}])/u;
 // Words are matched as whole tokens. Recognize inflections and numeric ranks.
 const words=[['перш(?:ий|а|е|і|ого|ої|их|у)','first'],['друг(?:ий|а|е|і|ого|ої|их|у)','second'],['трет(?:ій|я|є|і|ього|ьої|іх|ю)','third'],['четверт(?:ий|а|е|і|ого|ої|их|у)','fourth'],["п['’]ят(?:ий|а|е|і|ого|ої|их|у)",'fifth'],['шост(?:ий|а|е|і|ого|ої|их|у)','sixth'],['сьом(?:ий|а|е|і|ого|ої|их|у)','seventh'],['восьм(?:ий|а|е|і|ого|ої|их|у)','eighth'],["дев['’]ят(?:ий|а|е|і|ого|ої|их|у)",'ninth'],['десят(?:ий|а|е|і|ого|ої|их|у)','tenth']];
 const explicitWord=[];
 for(let i=0;i<words.length;i++){if(new RegExp('(?<![\\p{L}\\d])(?:'+words[i].join('|')+')(?![\\p{L}\\d])','u').test(q))explicitWord.push(i+1)}
 const explicitNumeric=[...q.matchAll(/(?<![\p{L}\d])(\d{1,4})(?:[- ]?(?:й|а|е|є|і|го|ої|их|st|nd|rd|th))(?![\p{L}\d])/gu)].map(x=>Number(x[1]));
 // Reverse direction must be explicit, unless the rank is an unambiguous
 // penultimate expression above. Do not silently interpret oldest as latest.
 if(reverse.test(q)){for(const n of [...explicitWord,...explicitNumeric])add(n);for(const x of q.matchAll(/(?<![\p{L}\d])(\d{1,4})\s+(?:з\s+кінця|від\s+кінця|from\s+(?:the\s+)?end)(?![\p{L}])/gu))add(Number(x[1]));}
 else if(explicitWord.length||explicitNumeric.length)return 0;
 if(/(?<![\p{L}])(?:найперш\p{L}*|найдавніш\p{L}*|earliest|oldest|first\s+ever|(?:з|від)\s+початку\s+в\s+порядку|(?:кілька|декілька|два|дві|три|чотири|п'ять)\s+останн\p{L}*|(?:last|latest|most\s+recent)\s+(?:\d+|two|three|four|five)\s+(?:days?|weekends?))(?![\p{L}])/u.test(q))return 0;
 if(choices.size===1)return [...choices][0];
 if(choices.size>1||/(?<![\p{L}])(?:з\s+кінця|від\s+кінця|from\s+(?:the\s+)?end)(?![\p{L}])/u.test(q))return 0;
 return null;
}
export function guardClearOrdinal(plan,question){
 const n=clearOrdinalHint(question),clear=plan.op==="last_clear_day"||plan.op==="last_clear_weekend";
 if(n===0)return {op:"unsupported"};
 if(n!==null){
  if(!clear)return {op:"unsupported"};
  const q=normalizeQueryHints(question).toLowerCase();
  const day=/(?<![\p{L}])(?:день|дня|дні|добу|доба|доби|діб|day|days)(?![\p{L}])/u.test(q);
  const weekend=/(?<![\p{L}])(?:вихідн\p{L}*|weekends?)(?![\p{L}])/u.test(q);
  if(day!==weekend&&plan.op!==(day?"last_clear_day":"last_clear_weekend"))return {op:"unsupported"};
  return validatePlan({...plan,ordinal:n});
 }
 // Unrecognized ordinal claims cannot be invented by the model.
 if(clear&&(plan.ordinal??1)!==1)return {op:"unsupported"};
 return plan;
}

// Normalize only recognized calendar/rank cues; the original question still
// goes to the model. This is shared by the Worker and browser validators.
// The lexicon is deliberately bounded, not a general translation system.
const HINT_ALIASES = [
 // Specific ordinal phrases must precede shorter word substitutions.
 ['third-to-last','предпредпоследн\\p{L}*|przedprzedostatn\\p{L}*|předpředposledn\\p{L}*|drittletzt\\p{L}*|antépénultième\\p{L}*|antepenúltim\\p{L}*'],
 ['second-to-last','предпоследн\\p{L}*|przedostatn\\p{L}*|předposledn\\p{L}*|vorletzt\\p{L}*|avant[- ]dern(?:ier|ière)s?|pénultième\\p{L}*|penúltim\\p{L}*'],
 ['oldest','сам\\p{L}*\\s+(?:перв\\p{L}*|ранн\\p{L}*|давн\\p{L}*)|najwcześniejsz\\p{L}*|najstarsz\\p{L}*|nejstarš\\p{L}*|nejranějš\\p{L}*|frühest\\p{L}*|ältest\\p{L}*|le plus ancien|la plus ancienne|más antigu\\p{L}*'],
 ['first','перв(?:ый|ая|ое|ые|ого|ой|ых|ую)|pierwsz\\p{L}*|prvn\\p{L}*|erst(?:e|en|er|es|em)|premi(?:er|ère)s?|primer(?:o|a|os|as)?'],
 ['second','втор(?:ой|ая|ое|ые|ого|ых|ую)|drug\\p{L}*|druh(?:ý|á|é|ého|ém|ou|é)|zweit(?:e|en|er|es|em)|deuxième|segund\\p{L}*'],
 ['third','трет(?:ий|ья|ье|ьи|ьего|ьей|ьих|ью)|trzec\\p{L}*|třet\\p{L}*|dritt(?:e|en|er|es|em)|troisième|tercer(?:o|a|os|as)?'],
 ['fourth','четв[её]рт\\p{L}*|czwart\\p{L}*|čtvrt\\p{L}*|viert(?:e|en|er|es|em)|quatrième|cuart\\p{L}*'],
 ['from the end','с конца|от конца|od końca|od konce|von hinten|vom ende|à partir de la fin|depuis la fin|desde el final|por la cola'],
 ['most recent','сам\\p{L}*\\s+недавн\\p{L}*|najświeższ\\p{L}*|nejnovějš\\p{L}*|zuletzt|jüngst\\p{L}*|les? plus récent\\p{L}*|la plus récente|más reciente\\p{L}*'],
 ['last two days','(?:два|две|три|четыре|пять)\\s+последн\\p{L}*\\s+(?:дн\\p{L}*|сут\\p{L}*)|(?:dwa|trzy|cztery|pięć)\\s+ostatni\\p{L}*\\s+dn\\p{L}*|posledn\\p{L}*\\s+(?:dva|tři|čtyři|pět)\\s+d\\p{L}*|letzten\\s+(?:zwei|drei|vier|fünf)\\s+tage|(?:deux|trois|quatre|cinq)\\s+derniers\\s+jours|(?:dos|tres|cuatro|cinco)\\s+últimos\\s+días'],
 // Relative periods. Do not equate rolling 30 days with a calendar month.
 ['through yesterday','до вчера|по вчерашний день|do wczoraj|do včerejška|bis gestern|jusqu[’\\x27]à hier|hasta ayer'],
 ['this year','в этом году|в текущем году|этот год|текущего года|w tym roku|bieżąc\\p{L}* roku|letos|v tomto roce|tento rok|dieses jahr|in diesem jahr|laufenden jahr|cette année|année en cours|este año|año en curso'],
 ['last year','в прошлом году|прошлого года|прошлый год|w zeszłym roku|w ubiegłym roku|poprzedni\\p{L}* rok\\p{L}*|loni|minul\\p{L}* rok\\p{L}*|v minulém roce|letztes jahr|im letzten jahr|vorigen jahr|l[’\\x27]année dernière|année dernière|el año pasado|año anterior'],
 ['this month','в этом месяце|этого месяца|текущего месяца|этот месяц|текущий месяц|w tym miesiącu|bieżąc\\p{L}* miesiąc\\p{L}*|tento měsíc|v tomto měsíci|diesen monat|dieser monat|in diesem monat|laufenden monat|ce mois[- ]ci|ce mois|mois en cours|este mes|mes actual|mes en curso'],
 ['last month','в прошлом месяце|за прошлый месяц|прошлого месяца|прошлый месяц|предыдущего месяца|предыдущий месяц|w zeszłym miesiącu|w ubiegłym miesiącu|poprzedni\\p{L}* miesiąc\\p{L}*|minulý měsíc|minulého měsíce|v minulém měsíci|minulém měsíci|letzten monat|letzter monat|im letzten monat|vorigen monat|le mois dernier|mois dernier|mois précédent|el mes pasado|mes pasado|mes anterior'],
 ['last week','на прошлой неделе|прошлой недели|прошлую неделю|прошлая неделя|w zeszłym tygodniu|w ubiegłym tygodniu|poprzedni\\p{L}* tydzień|minulý týden|minulého týdne|v minulém týdnu|letzte woche|letzten woche|la semaine dernière|semaine dernière|semaine précédente|la semana pasada|semana pasada|semana anterior'],
 ['yesterday','вчера|вчерашн\\p{L}*|wczoraj|včera|gestern|hier|ayer'],
 ['today','сегодня|dzisiaj|dziś|dnes|heute|aujourd[’\\x27]hui|hoy'],
 ['tomorrow','завтра|jutro|zítra|morgen|demain|mañana'],
 ['next month','в следующем месяце|следующ\\p{L}* месяц\\p{L}*|w przyszłym miesiącu|następn\\p{L}* miesiąc\\p{L}*|příšt\\p{L}* měsíc\\p{L}*|v příštím měsíci|nächsten monat|nächster monat|mois prochain|próximo mes|mes que viene'],
 ['forecast','прогноз\\p{L}*|prognoz\\p{L}*|předpověď|prognose\\p{L}*|prévision\\p{L}*|pronóstico\\p{L}*'],
 // Alert-free phrases must be normalized before day/weekend nouns.
 ['without alerts','без\\s+(?:един\\p{L}*\\s+|каких-либо\\s+|воздушн\\p{L}*\\s+)*тревог\\p{L}*|bez\\s+(?:żadn\\p{L}*\\s+|lotnicz\\p{L}*\\s+)*alarm\\p{L}*(?:\\s+lotnicz\\p{L}*)?|bez\\s+(?:jakýchkoli\\s+|leteck\\p{L}*\\s+)*(?:poplach\\p{L}*|alarm\\p{L}*)|ohne\\s+(?:jeglich\\p{L}*\\s+|einen?\\s+)*(?:luftalarm\\p{L}*|alarme?\\p{L}*)|(?:luftalarm|alarm)frei\\p{L}*|sans\\s+(?:aucun\\p{L}*\\s+|la moindre\\s+)?(?:alerte\\p{L}*|alarme\\p{L}*)(?:\\s+aérien\\p{L}*)?|sin\\s+(?:ningun\\p{L}*\\s+)?(?:alerta\\p{L}*|alarma\\p{L}*)(?:\\s+aérea\\p{L}*)?'],
 ['weekend','выходн\\p{L}*|weekend\\p{L}*|víkend\\p{L}*|wochenend\\p{L}*|week[- ]end\\p{L}*|fin(?:es)? de semana'],
 ['day','день|дня|дней|дни|сутки|суток|dzień|dnia|dni|den|dne|dny|dnů|tag|tage|tagen|tages|jour|jours|día|días'],
 // Common month names and grammatical cases; shared spellings map identically.
 ['january','январ\\p{L}*|stycze\\p{L}*|styczni\\p{L}*|leden|ledna|lednu|januar\\p{L}*|janvier|enero'],
 ['february','феврал\\p{L}*|luty|lutego|lutym|únor\\p{L}*|februar\\p{L}*|février|febrero'],
 ['march','март\\p{L}*|marzec|marca|marcu|březen|března|březnu|märz|mars|marzo'],
 ['april','апрел\\p{L}*|kwiecień|kwietni\\p{L}*|duben|dubna|dubnu|april\\p{L}*|avril|abril'],
 ['may','май|мая|мае|maja|maju|květen|května|květnu|mai|mayo'],
 ['june','июн\\p{L}*|czerwiec|czerwca|czerwcu|červen|června|červnu|juni|juin|junio'],
 ['july','июл\\p{L}*|lipiec|lipca|lipcu|červenec|července|červenci|juli|juillet|julio'],
 ['august','август\\p{L}*|sierpień|sierpni\\p{L}*|srpen|srpna|srpnu|august\\p{L}*|août|agosto'],
 ['september','сентябр\\p{L}*|wrzesień|wrześni\\p{L}*|září|september\\p{L}*|septembre|septiembre|setiembre'],
 ['october','октябр\\p{L}*|październik\\p{L}*|říjen|října|říjnu|oktober\\p{L}*|octobre|octubre'],
 ['november','ноябр\\p{L}*|listopad\\p{L}*|november\\p{L}*|novembre|noviembre'],
 ['december','декабр\\p{L}*|grudzień|grudni\\p{L}*|prosinec|prosince|prosinci|dezember\\p{L}*|décembre|diciembre']
];
const HINT_RULES=HINT_ALIASES.map(([word,forms])=>[word,new RegExp('(?<![\\p{L}\\p{N}])(?:'+forms+')(?![\\p{L}\\p{N}])','giu')]);
const HINT_MONTH='(?:january|february|march|april|may|june|july|august|september|october|november|december)';
export function normalizeQueryHints(question){
 let q=String(question||'').normalize('NFC').replace(/[’‘ʼ]/g,"'");
 // "third-to-last" and "second-to-last" emitted by the rules are
 // consumed by the existing rank guard. Keep the underlying text intact.
 for(const [word,re] of HINT_RULES)q=q.replace(re,word);
 // French/Spanish prepositions between date parts and Central European
 // day-dot notation. Retain the day so it cannot become a whole month.
 q=q.replace(new RegExp('(\\b\\d{1,2})\\s*(?:\\.\\s*|de\\s+)('+HINT_MONTH+')\\b','giu'),'$1 $2')
    .replace(new RegExp('('+HINT_MONTH+')\\s+de\\s+(20\\d{2})\\b','giu'),'$1 $2');
 // The rank parser recognizes numeric positions from the end.
 q=q.replace(/(\b\d{1,3})\.\s+from the end\b/giu,'$1 from the end');
 return q;
}

// Shared typed clarifications and in-memory follow-up context.
export const CLARIFICATION_FIELDS=Object.freeze(['city','cities','other_city','metric','period']);
export const CLARIFICATION_TTL=10*60*1000;
export const MAX_CLARIFICATION_ROUNDS=3;
const CITY_ALIASES={
 kyiv:'київ|києв(?:і|а|у|ом)|киев(?:е|а|у|ом)?|kyiv|kiev|kiew|kyjev(?:ě|a|u)?|kij(?:ów|owie|owa|ow)',
 kharkiv:'харків|харков(?:і|а|у|ом|е)?|kharkiv|kharkov|chark(?:ów|owie|ov|ow|iv)',
 zaporizhzhia:'запоріжж(?:я|і|ю|ям)|запорожь(?:е|я|ю|ем)|zaporizhzhia|zaporizhia|zaporozhye|zaporischschja|zaporoże|záporoží',
 cherkasy:'черкас(?:и|ах|ам|ами)|черкассы|cherkasy|cherkassy|czerkasy|čerkasy',
 zhytomyr:'житомир(?:і|а|у|ом|е)?|zhytomyr|zhitomir|żytomierz|žytomyr',
 dnipro:'дніпр(?:о|і|а|у|ом)|днепр(?:е|а|у|ом)?|dnipro|dnepr|dnipró|dniepr|dniprovi|dnipru',
 khmelnytskyi:'хмельницьк(?:ий|ому|ого|им)|хмельницк(?:ий|ом|ого|им)|khmelnytskyi|khmelnytsky|khmelnitsky|chmielnicki|chmelnyckyj',
 poltava:'полтав(?:а|і|и|у|ою|е|ой)|poltava|połtawa',
 rivne:'рівн(?:е|ому|ого|им)|ровно|ровне|rivne|rovno|równe',
 sumy:'сум(?:и|ах|ам|ами|ы)|sumy',
 vinnytsia:'вінниц(?:я|і|ю|ею)|винниц(?:а|е|ы|у|ей)|vinnytsia|vinnitsa|winnica|vinnycja',
 kropyvnytskyi:'кропивницьк(?:ий|ому|ого|им)|кропивницк(?:ий|ом|ого|им)|kropyvnytskyi|kropyvnytsky|kropiwnicki',
 lviv:'львів|львов(?:і|а|у|ом|е)?|lviv|lvov|lwiw|lwów|lwowie|lvov(?:ě|a)|lemberg',
 chernihiv:'чернігів|чернігов(?:і|а|у|ом)|чернигов(?:е|а|у|ом)?|chernihiv|chernigov|czernihów|černihiv',
 odesa:'одес(?:а|і|и|у|ою|са|се|сы|су|сой)|odesa|odessa',
 kherson:'херсон(?:і|а|у|ом|е)?|kherson|cherson',
 mykolaiv:'миколаїв|миколаєв(?:і|а|у|ом)|николаев(?:е|а|у|ом)?|mykolaiv|nikolaev|mykolajiw|mikołajów',
 lutsk:'луцьк(?:у|а|ом)?|луцк(?:е|а|у|ом)?|lutsk|luck|łuck|luc[ck]',
 uzhhorod:'ужгород(?:і|а|у|ом|е)?|uzhhorod|uzhgorod|użhorod|užhorod',
 ivano_frankivsk:'івано[- ]франківськ(?:у|а|ом)?|ивано[- ]франковск(?:е|а|у|ом)?|ivano[- ]frankivsk|iwanofrankiwsk|iwan[oó][- ]frankiwsk',
 ternopil:'тернопіль|тернопол(?:і|я|ю|ем|ь|е)|ternopil|ternopol|tarnopol',
 chernivtsi:'чернівц(?:і|ях|ям|ями|ів)|черновц(?:ы|ах|ам|ами|ов)|chernivtsi|chernovtsy|czerniowce|černivci|czernowitz',
 sevastopol:'севастопол(?:ь|і|я|ю|ем|е)|sevastopol|sebastopol|sewastopol'
};
const CITY_PATTERNS=Object.keys(CITIES).map(k=>[k,new RegExp('(?<![\\p{L}\\p{N}])(?:'+CITY_ALIASES[k]+'|'+k+')(?![\\p{L}\\p{N}])','giu')]);
export function detectedCities(question){
 const q=String(question||'').normalize('NFC');
 return CITY_PATTERNS.flatMap(([k,r])=>{r.lastIndex=0;const m=r.exec(q);return m?[[k,m.index]]:[]}).sort((a,b)=>a[1]-b[1]).map(x=>x[0]);
}
export function metricHint(question){
 const q=String(question||'').normalize('NFC');
 const duration=/(?:час\s+під\s+тривог|скільки\s+часу|триваліст|тривалістю|годин|хвилин|длительност|время\s+под|часов|минут|duration|time\s+under|time\s+spent|hours?|minutes?|czas\s+pod|czas\s+trwania|godzin|doba\s+trvání|délk|hodin|dauer|stunden|durée|heures|duración|horas)/iu.test(q);
 const count=/(?:кількіст|кількістю|кількість|число\s+тривог|скільки\s+(?:повітряних\s+)?тривог|частіш|найчаст|частот|(?:найбільше|найменше|більше|менше)\s+(?:повітряних\s+)?тривог|количеств|сколько\s+(?:воздушных\s+)?тревог|число\s+тревог|частот|(?:больше|меньше)\s+(?:всего\s+)?(?:воздушных\s+)?тревог|(?:alert\s+count|count\s+of|number\s+of|how\s+many|more\s+alerts|most\s+alerts|fewer\s+alerts|fewest\s+alerts|frequen)|liczb|ile\s+alarm|najwięcej\s+alarm|najmniej\s+alarm|počet|kolik\s+poplach|nejvíce\s+poplach|anzahl|wie\s+viele|meisten\s+luftalarm|nombre|combien|plus\s+d[’']alert|cantidad|cuántas?\s+alert|más\s+alert)/iu.test(q);
 return duration&&count?'both':duration?'seconds':count?'count':null;
}
const CLARIFICATION_COPY={
 city:['Для якого міста? Наприклад, Київ.','Which city? For example, Kyiv.','Наприклад, Київ','For example, Kyiv'],
 cities:['Які два міста потрібно порівняти? Наприклад, Київ і Львів.','Which two cities should be compared? For example, Kyiv and Lviv.','Наприклад, Київ і Львів','For example, Kyiv and Lviv'],
 other_city:['З яким містом порівняти?','Which other city should be compared?','Наприклад, Львів','For example, Lviv'],
 metric:['За яким показником: кількістю тривог чи часом під тривогою?','Which metric: alert count or time under alert?','Наприклад, за кількістю тривог','For example, alert count'],
 period:['За який період? Наприклад, листопад 2026 або минулий місяць.','Which period? For example, November 2026 or last month.','Наприклад, листопад 2026','For example, November 2026']
};
export function formatClarification(field,lang='uk',placeholder=false){
 const copy=CLARIFICATION_COPY[field];
 if(!CLARIFICATION_FIELDS.includes(field)||!copy)throw Error('invalid_plan');
 return copy[(placeholder?2:0)+(lang==='en'?1:0)];
}
export function makeClarificationContext(question,field,rounds=0,now=Date.now()){
 if(!CLARIFICATION_FIELDS.includes(field)||!Number.isInteger(rounds)||rounds<0||rounds>=MAX_CLARIFICATION_ROUNDS)return null;
 return {question,field,rounds,expiresAt:now+CLARIFICATION_TTL};
}
export function resolveClarificationInput(input,pending,now=Date.now()){
 const text=String(input||'').trim();
 const fresh={question:text,rounds:0,followup:false,tooLong:text.length>500};
 if(!pending||now>=pending.expiresAt||pending.rounds>=MAX_CLARIFICATION_ROUNDS||text.length>120)return fresh;
 // An independently phrased question starts a new conversation; the explicit
 // New question control and examples do so even for short fragments.
 const startsQuestion=/^(?:[¿¡]\s*)?(?:скільки|коли|чому|наскільки|де|чи|яке|який|яка|які|у\s+який|в\s+який|порівняй|порівняйте|сколько|когда|где|какой|сравни|what|when|where|which|how|why|compare|ile|kiedy|gdzie|który|porównaj|kdy|kolik|kde|který|wann|wo|welch|wie|vergleiche|quand|où|quel|combien|comparez|cuándo|dónde|qué|cuánt|compara)(?![\p{L}])/iu.test(text);
 const simpleCity=['city','cities','other_city'].includes(pending.field)&&detectedCities(text).length&&text.length<=65&&!startsQuestion;
 const simpleMetric=pending.field==='metric'&&metricHint(text)&&!detectedCities(text).length&&text.length<=45;
 if((startsQuestion||/[?？]/u.test(text))&&!simpleMetric&&!simpleCity)return fresh;
 if(!text)return fresh;
 const question=pending.question+'\n[Clarification: '+pending.field+'] '+text;
 return {question,rounds:pending.rounds+1,followup:true,tooLong:question.length>500};
}



// Record windows use the verified local calendar series, including zero days.
export function validateRecord(p){
 exactKeys(p,['op','city','unit','direction','metric','from','to']);
 if(!Object.hasOwn(CITIES,p.city)||!['day','week','month','year'].includes(p.unit)||
    !['min','max'].includes(p.direction)||!['count','seconds','both'].includes(p.metric))fail('invalid_plan');
 if((p.from!==undefined||p.to!==undefined)&&dayNum(p.from)>dayNum(p.to))fail('invalid_range');
 return p;
}
function calendarRecord(idx,p){
 const c=idx.cities[p.city],from=p.from??c.start,to=p.to??c.end;
 const rows=series(idx,p.city,from,to),windows=[];
 for(let i=0;i<rows.length;i++){
  const first=rows[i],date=first.date;
  if(p.unit==='week'&&first.weekday!==1||p.unit==='month'&&!date.endsWith('-01')||p.unit==='year'&&!date.endsWith('-01-01'))continue;
  const [y,m]=date.split('-').map(Number);
  const length=p.unit==='day'?1:p.unit==='week'?7:p.unit==='month'?new Date(Date.UTC(y,m,0)).getUTCDate():(new Date(Date.UTC(y,1,29)).getUTCMonth()===1?366:365);
  if(i+length>rows.length)break;
  windows.push({from:date,to:rows[i+length-1].date,...total(rows.slice(i,i+length))});
  i+=length-1;
 }
 const records=[];
 if(windows.length)for(const metric of p.metric==='both'?['count','seconds']:[p.metric]){
  const best=Math[p.direction](...windows.map(w=>w[metric]));
  records.push({metric,best,dates:windows.filter(w=>w[metric]===best)});
 }
 return {...p,scope:c.source_type,records,windows:windows.length,first:windows[0]?.from,last:windows.at(-1)?.to,generatedAt:idx.meta.generated_at};
}
function recordText(r,uk,includeSource){
 const names=uk?{day:'дні',week:'тижні (пн–нд)',month:'місяці',year:'роки'}:{day:'days',week:'weeks (Mon–Sun)',month:'months',year:'years'};
 if(!r.windows)return uk?'У вибраному діапазоні немає жодного повного календарного періоду для порівняння.':'No complete calendar periods in this range.';
 const label=w=>r.unit==='year'?w.from.slice(0,4):r.unit==='month'?new Intl.DateTimeFormat(uk?'uk-UA':'en-GB',{month:'long',year:'numeric',timeZone:'UTC'}).format(new Date(w.from)).replace(/\s+р\.$/u,''):readableRange(w.from,w.to,uk);
 const lines=[CITIES[r.city][uk?0:1]+' · '+(uk?'повні календарні ':'complete calendar ')+names[r.unit]+' · '+readableRange(r.first,r.last,uk)];
 for(const {metric,best,dates} of r.records){
  const max=r.direction==='max',count=metric==='count';
  const title=uk?(count?(max?'Найбільше тривог':'Найменше тривог'):(max?'Найбільше часу під тривогою':'Найменше часу під тривогою')):(count?(max?'Most alerts':'Fewest alerts'):(max?'Most time under alert':'Least time under alert'));
  const ties=dates.length===r.windows&&dates.length>1?(uk?'усі періоди':'all periods'):dates.map(label).join(', ');
  lines.push(title+': '+(count?numberText(best,uk):durationText(best,uk,true))+' — '+ties+'.');
 }
 if(r.windows===1)lines.push(uk?'Доступний лише один повний період.':'Only one complete period is available.');
 const note=scopeNotes([r],uk);if(note)lines.push(note);
 if(includeSource)lines.push(formatSource(r.generatedAt,uk?'uk':'en'));
 return lines.join('\n');
}
