// Relative dates are calculated independently of the LLM, in Europe/Kyiv calendar days.
import {dayNum,iso,normalizeQueryHints,OPS,validatePlan,detectedCities,metricHint} from './ask-inline-core.mjs?v=20261218-episode-records1';
function range(from,to){return {from,to}}
function fullRange(from,to){return dayNum(from)<=dayNum(to)?range(from,to):null}
function monthStart(y,m){return String(y).padStart(4,'0')+'-'+String(m).padStart(2,'0')+'-01'}
// An explicit name + year for the current month is month-to-date, unless
// the question specifies individual dates or an explicitly prospective period.
const MONTHS=[
 'january|січень|січня|січні','february|лютий|лютого|лютому','march|березень|березня|березні','april|квітень|квітня|квітні','may|травень|травня|травні','june|червень|червня|червні','july|липень|липня|липні','august|серпень|серпня|серпні','september|вересень|вересня|вересні','october|жовтень|жовтня|жовтні','november|листопад|листопада|листопаді','december|грудень|грудня|грудні'
];
function namedCurrentMonth(question,asOf){
 const y=asOf.slice(0,4),m=Number(asOf.slice(5,7)),name='(?:'+MONTHS[m-1]+')',all='(?:'+MONTHS.join('|')+')';
 const named=new RegExp('(?<![\\p{L}\\d])'+name+'\\s+'+y+'(?![\\p{L}\\d])','iu');
 const specific=new RegExp('(?<![\\p{L}\\d])\\d{1,2}(?:st|nd|rd|th|[-–—]\\d{1,2})?\\s+'+all+'(?![\\p{L}])|(?<![\\p{L}])'+all+'\\s+\\d{1,2}(?:st|nd|rd|th)?(?!\\d)|\\d{4}-\\d{2}-\\d{2}|\\b\\d{1,2}[./]\\d{1,2}[./]\\d{2,4}\\b','iu');
 const forward=/\b(?:forecast|predict|tomorrow|next month|will|by the end of|until the end of)\b|(?:прогноз|(?<![\p{L}])(?:буде|будуть|почнеться|почнуться|завтра)(?![\p{L}])|наступного місяця|до кінця місяця)/iu;
 return named.test(question)&&!specific.test(question)&&!forward.test(question);
}
export function calendarPeriods(question,asOf){
 question=normalizeQueryHints(question);
 const n=dayNum(asOf),y=Number(asOf.slice(0,4)),m=Number(asOf.slice(5,7)),yesterday=iso(n-1),start=monthStart(y,m);
 const lastMonthStart=monthStart(m===1?y-1:y,m===1?12:m-1);
 const weekStart=n-(new Date(n*86400000).getUTCDay()+6)%7;
 const entries=[
  {label:'year_to_date',pattern:/\b(?:this year|year to date|current year)\b|(?<![\p{L}])(?:цього року|поточного року)(?![\p{L}])/iu,period:fullRange(monthStart(y,1),yesterday)},
  {label:'last_year',pattern:/\b(?:last year|previous year)\b|(?<![\p{L}])(?:минулого року|минулий рік|попереднього року)(?![\p{L}])/iu,period:range(monthStart(y-1,1),iso(dayNum(monthStart(y,1))-1))},
  {label:'month_to_date',pattern:/\b(?:this month|month to date|current month)\b|(?<![\p{L}])(?:цього місяця|поточного місяця|цей місяць)(?![\p{L}])/iu,period:fullRange(start,yesterday)},
  {label:'last_month',pattern:/\b(?:last month|previous month)\b|(?<![\p{L}])(?:минулого місяця|минулий місяць|попереднього місяця|попередній місяць)(?![\p{L}])/iu,period:range(lastMonthStart,iso(dayNum(start)-1))},
  {label:'last_week',pattern:/\b(?:last week|previous week)\b|(?<![\p{L}])(?:минулого тижня|минулий тиждень|попереднього тижня|попередній тиждень)(?![\p{L}])/iu,period:range(iso(weekStart-7),iso(weekStart-1))},
  {label:'yesterday',pattern:/\byesterday\b|(?<![\p{L}])(?:вчора|учора)(?![\p{L}])/iu,period:range(yesterday,yesterday)}
 ];
 let found=entries.filter(e=>e.pattern.test(question)).map(({label,period})=>({label,period}));
 if(namedCurrentMonth(question,asOf)&&!found.some(e=>e.label==='month_to_date'))found.push({label:'named_current_month',period:fullRange(start,yesterday)});
 // 'this year/month ... through yesterday' denotes the full elapsed period, not two comparisons.
 if(found.length===2&&found.some(e=>e.label==='yesterday')&&found.some(e=>['year_to_date','month_to_date','named_current_month'].includes(e.label))&&/\b(?:through|until|to|up to) yesterday\b|до (?:вчора|учора)/iu.test(question))found=found.filter(e=>e.label!=='yesterday');
 return found;
}
export function calendarPlanGuard(plan,question,asOf){
 question=normalizeQueryHints(question);
 const found=calendarPeriods(question,asOf);
 if(!found.length||plan.op==='unsupported'||plan.op==='clarify')return plan;
 if(found.some(e=>!e.period))throw Error('empty_relative_period');
 const eq=(p,a,b)=>p.from===a&&p.to===b;
 if(plan.op==='compare'){
  const actual=[{from:plan.from,to:plan.to},{from:plan.other_from,to:plan.other_to}];
  if(!found.every(({period:p})=>actual.some(a=>eq(p,a.from,a.to))))throw Error('relative_date_mismatch');
  // One relative calendar range without an explicit date/month is normally a shared period.
  const explicit=/\d{1,4}[-./]\d|\b20\d{2}\b|\b(?:january|february|march|april|may|june|july|august|september|october|november|december)\b|(?:січ|лют|берез|квіт|трав|черв|лип|серп|верес|жовт|листопад|груд)/iu.test(question);
  if(found.length===1&&!explicit&&!actual.every(a=>eq(found[0].period,a.from,a.to)))throw Error('relative_date_mismatch');
  return plan;
 }
 if(found.length!==1)throw Error('ambiguous_relative_period');
 const p=found[0].period;
 if(!eq(p,plan.from,plan.to))throw Error('relative_date_mismatch');
 return plan;
}


// Only open calendar periods may be shortened to the latest *verified*
// completed date. An explicit historical range is never silently shortened.
export function fitOpenPeriods(plan,question,asOf,idx){
 plan=guardWeekdayRange(plan,question,asOf);
 if(plan.op==='unsupported'||plan.op==='clarify')return plan;
 const open=calendarPeriods(question,asOf).filter(x=>['year_to_date','month_to_date','named_current_month'].includes(x.label)&&x.period).map(x=>x.period);
 const matches=(a,b)=>open.some(x=>x.from===a&&x.to===b);
 if(!open.length)return plan;
 const p={...plan};
 const keys=plan.op==='rank'?Object.keys(idx.cities).filter(k=>plan.city!=='oblast_centers'||k!=='sevastopol'):[plan.city];
 const endFor=keys=>keys.map(k=>idx.cities[k].end).sort()[0];
 const clip=(from,to,keys)=>{const end=endFor(keys);return matches(from,to)&&end>=from&&end<to?end:to};
 if(plan.op==='compare'&&plan.from===plan.other_from&&plan.to===plan.other_to){
  p.to=clip(plan.from,plan.to,[plan.city,plan.other_city]);p.other_to=p.to;
 }else{
  p.to=clip(plan.from,plan.to,keys);
  if(plan.op==='compare')p.other_to=clip(plan.other_from,plan.other_to,[plan.other_city]);
 }
 return p;
}

// A date-free weekday comparison uses the full verified history of the city.
// For unfamiliar language/ambiguous period or any partial date, fail closed.
const WEEKDAY_QUESTION=/(?<![\p{L}])(?:день|дня|дні|днів|днями|днях|днем|дню)\s+(?:\p{L}+\s+)?(?:тижн|недел)\p{L}*|day(?:s)?\s+of\s+(?:the\s+)?week|weekdays?|dzień\s+tygodnia|dni\s+tygodnia|den\s+(?:v\s+)?týdnu|dny\s+(?:v\s+)?týdnu|wochentag\p{L}*|jours?\s+de\s+la\s+semaine|días?\s+de\s+la\s+semana/iu;
const FULL_HISTORY=/(?<![\p{L}])(?:за\s+весь\s+час|за\s+всі\s+роки|за\s+всю\s+історію|з\s+початку\s+спостережень|за\s+все\s+время|за\s+всю\s+историю|с\s+начала\s+наблюдений|(?:across|over|for)\s+(?:the\s+)?(?:entire|full|available)\s+(?:history|period)|all[- ]time|ever|od\s+początku\s+obserwacji|od\s+začátku\s+pozorování|seit\s+beginn\s+der\s+aufzeichnungen|depuis\s+le\s+début\s+des\s+observations|desde\s+el\s+inicio\s+de\s+las\s+observaciones)(?![\p{L}])/giu;
const PERIOD_CUE=/(?:\d|\b(?:january|february|march|april|may|june|july|august|september|october|november|december|today|yesterday|tomorrow|recent|recently|since|between|before|after|during|last|previous|current|next|this|past|spring|summer|autumn|fall|winter|month|year|forecast|predict|will)\b|(?<![\p{L}])(?:січ|лют|берез|квіт|трав|черв|лип|серп|верес|жовт|листопад|груд|вчора|учора|сьогодні|завтра|минул|попередн|останн|цього|цей|поточн|наступн|протягом|упродовж|після|перед|відтоді|нещодавно|нещодавн|від\s+початку|з\s+початку|місяц|року|років|рік|влітку|взимку|восени|навесні|літн|зимов|осінн|веснян|прогноз|буде|будуть|месяц|год|недавн|прошл|после|перед|весной|летом|осенью|зимой|за\s+(?:тижн|декілька|кілька|більше|менше)|(?:od|po|przed|w\s+ciągu|przez|během|před|po|seit|nach|vor|während|depuis|avant|après|pendant|durante|desde|antes|después)\s+)\p{L}*)/iu;
export function guardWeekdayRange(plan,question,asOf){
 if(plan.op!=='weekday_average')return plan;
 const raw=String(question||'').normalize('NFC');
 const normalized=normalizeQueryHints(raw).replace(FULL_HISTORY,' ');
 // Calendar hints are checked before permitting the all-history default.
 const hasPeriod=calendarPeriods(raw,asOf).length>0||PERIOD_CUE.test(normalized);
 if(WEEKDAY_QUESTION.test(raw)&&!hasPeriod){
  const {from,to,...p}=plan;return p;
 }
 if(plan.from===undefined||plan.to===undefined)throw Error('weekday_period_required');
 return plan;
}


// Independently identify common missing fields. Never guess a city. The model
// still interprets the original text; these bounded guards are not translation.
const GEO_RANK=/^\s*(?:де\b|де(?!\p{L})|(?:у|в)\s+якому\s+(?:місті|обласному\s+центрі)|(?:яке\s+місто|який\s+обласний\s+центр)|где(?!\p{L})|в\s+каком\s+городе|какой\s+город|where\b|which\s+city\b|gdzie\b|które\s+miasto|kde\b|které\s+město|wo\b|welche\s+stadt|où\b|quelle\s+ville|dónde\b|qué\s+ciudad)/iu;
const EXTREMUM=/(?:найбільш|найменш|найчаст|найрід|більше|менше|больше|меньше|most|least|fewest|highest|lowest|najwięcej|najmniej|nejvíce|nejméně|meisten|wenigsten|plus|moins|más|menos)/iu;
const MINIMUM=/(?:найменш|найрід|менше|меньше|least|fewest|lowest|najmniej|nejméně|wenigsten|moins|menos)/iu;
const COMPARE_INTENT=/(?:порівня|сравн|compare|comparison|porówn|porovná|vergleich|compara)/iu;
const CLEAR_INTENT=/(?:без\s+(?:жодн\p{L}+\s+)?(?:повітрян\p{L}+\s+)?тривог|без\s+(?:воздушн\p{L}+\s+)?тревог|alert[- ]free|without\s+(?:any\s+)?(?:air[- ]raid\s+)?alerts)/iu;
const ALERT_INTENT=/(?:тривог|тревог|alert|alarm|poplach|alerte|alarma)/iu;
const NONHISTORICAL=/(?:\b(?:forecast|predict|tomorrow|today|next month|casualt\w*|deaths|fatalit\w*)\b|(?<!\p{L})(?:завтра|сьогодні|прогноз\p{L}*|буде|будуть|загибл\p{L}*|загину\p{L}*|поранен\p{L}*)(?!\p{L}))/iu;
const clarify=field=>({op:'clarify',field});
function inferredIntent(q){
 if(WEEKDAY_QUESTION.test(q))return 'weekday_average';
 if(GEO_RANK.test(q)&&EXTREMUM.test(q)&&ALERT_INTENT.test(q))return 'rank';
 if(COMPARE_INTENT.test(q))return 'compare';
 if(CLEAR_INTENT.test(q))return 'last_clear_day';
 if(ALERT_INTENT.test(q)&&metricHint(q))return 'total';
 return null;
}
function hasRequestedPeriod(q,asOf){
 return calendarPeriods(q,asOf).length>0||PERIOD_CUE.test(normalizeQueryHints(q).replace(FULL_HISTORY,' ').replace(/(?:22|23)\s+(?:міст\p{L}*|cities|обласн\p{L}*|regional\s+capitals)/giu,' '));
}
function explicitRankScope(q){return /(?:обласн\p{L}*\s+центр|regional\s+capital|oblast\s+capital)/iu.test(q)?'oblast_centers':'all'}
function bareRankMonth(q,asOf){
 // A bare, single month in a broad geographic ranking means its latest
 // occurrence. Other explicit date/range clues are not silently replaced.
 const t=normalizeQueryHints(q).replace(/(?:22|23)\s+(?:міст\p{L}*|cities|обласн\p{L}*|regional\s+capitals)/giu,' ');
 if(/\d|(?:\b(?:since|between|before|after|last|previous|this|past|next|year)\b)|(?:минул|попередн|наступн|цього|року|після|перед)/iu.test(t))return null;
 const matches=MONTHS.flatMap((m,i)=>new RegExp('(?<![\\p{L}\\d])(?:'+m+')(?![\\p{L}\\d])','iu').test(t)?[i+1]:[]);
 if(matches.length!==1)return null;
 const month=matches[0],current=Number(asOf.slice(5,7)),year=Number(asOf.slice(0,4))-(month>current?1:0);
 const from=monthStart(year,month);
 const end=iso(dayNum(monthStart(month===12?year+1:year,month===12?1:month+1))-1);
 const to=end>=asOf?iso(dayNum(asOf)-1):end;
 return fullRange(from,to);
}
// Narrow all-history single-episode extrema, not daily totals or interval-filtered queries.
const EPISODE_SHORTEST=/(?:найкоротш\p{L}*\s+(?:повітрян\p{L}*\s+)?тривог\p{L}*|самая\s+короткая\s+(?:воздушная\s+)?тревога|(?:shortest|briefest)\s+(?:single\s+)?(?:air[- ]raid\s+)?alert\b(?![- ]free)|najkrótsz\p{L}*\s+alarm\p{L}*|nejkratš\p{L}*\s+(?:leteck\p{L}*\s+)?poplach\p{L}*|kürzest\p{L}*\s+luftalarm\p{L}*|alerte\s+(?:aérienne\s+)?la\s+plus\s+courte|alerta\s+(?:aérea\s+)?más\s+corta)/iu;
const EPISODE_LONGEST=/(?:найдовш\p{L}*\s+(?:повітрян\p{L}*\s+)?тривог\p{L}*|самая\s+длинная\s+(?:воздушная\s+)?тревога|longest\s+(?:single\s+)?(?:air[- ]raid\s+)?alert\b(?![- ]free)|najdłuższ\p{L}*\s+alarm\p{L}*|nejdelš\p{L}*\s+(?:leteck\p{L}*\s+)?poplach\p{L}*|längst\p{L}*\s+luftalarm\p{L}*|alerte\s+(?:aérienne\s+)?la\s+plus\s+longue|alerta\s+(?:aérea\s+)?más\s+larga)/iu;
const EPISODE_FIRST=/(?:перш(?:а|ої|у|ою)\s+(?:повітрян\p{L}*\s+)?тривог(?:а|и|у|ою)|перв(?:ая|ой|ую)\s+(?:воздушн\p{L}*\s+)?тревог(?:а|и|у|ой)|\bfirst\s+(?:single\s+)?(?:air[- ]raid\s+)?alert\b(?![- ]free)|pierwsz\p{L}*\s+alarm\p{L}*|první\s+(?:leteck\p{L}*\s+)?poplach\p{L}*|erst\p{L}*\s+luftalarm\p{L}*|première\s+alerte(?:\s+aérienne)?|primera\s+alerta(?:\s+aérea)?)/iu;
const EPISODE_LAST=/(?:останн(?:я|ьої|ю|ьою)\s+(?:повітрян\p{L}*\s+)?тривог(?:а|и|у|ою)|востаннє\s+(?:була\s+|почалася\s+|лунала\s+)?(?:повітрян\p{L}*\s+)?тривога|последн(?:яя|ей|юю)\s+(?:воздушн\p{L}*\s+)?тревог(?:а|и|у|ой)|\b(?:last|latest|most recent)\s+(?:single\s+)?(?:air[- ]raid\s+)?alert\b(?![- ]free)|ostatni\p{L}*\s+alarm\p{L}*|poslední\s+(?:leteck\p{L}*\s+)?poplach\p{L}*|letzt\p{L}*\s+luftalarm\p{L}*|dernière\s+alerte(?:\s+aérienne)?|última\s+alerta(?:\s+aérea)?)/iu;
export function episodeExtremumPlan(question,asOf){
 const q=String(question||'').normalize('NFC').replace(/\[clarification: city\]/giu,' ');
 const intents=[['shortest_alert',EPISODE_SHORTEST],['longest_alert',EPISODE_LONGEST],['first_alert',EPISODE_FIRST],['last_alert',EPISODE_LAST]].filter(([,re])=>re.test(q));
 if(!intents.length)return null;
 if(intents.length!==1||(/(?:найкоротш|shortest|briefest)/iu.test(q)&&/(?:найдовш|longest)/iu.test(q))||/(?:перш\p{L}*\s+(?:та|і|й)\s+останн|first\s+and\s+last)/iu.test(q)||NONHISTORICAL.test(q)||COMPARE_INTENT.test(q)||GEO_RANK.test(q)||CLEAR_INTENT.test(q)||WEEKDAY_QUESTION.test(q))return {op:'unsupported'};
 // Strip ONLY the recognized single-episode phrase before looking for date
 // conditions ("last alert" is not the same as "last month").
 const [op,re]=intents[0];
 const t=q.replace(re,' ').replace(FULL_HISTORY,' ').replace(/since\s+(?:the\s+)?records?\s+began|since\s+(?:the\s+)?start\s+of\s+(?:the\s+)?observations|за\s+всю\s+доступну\s+історію/giu,' ');
 if(PERIOD_CUE.test(normalizeQueryHints(t))||calendarPeriods(t,asOf).length||/\b(?:except|only|excluding|during|night|days|weekends|second|third|top|under|over|before|after)\b|(?:крім|тільки|лише|за винятком|вночі|вдень|вихідн|друг[ауі]|треть[ауі]|област)/iu.test(t))return {op:'unsupported'};
 const cities=detectedCities(q);
 if(!cities.length)return {op:'clarify',field:'city'};
 if(cities.length!==1)return {op:'unsupported'};
 return {op,city:cities[0]};
}

export function guardClarification(p,question,asOf){
 const episode=episodeExtremumPlan(question,asOf);if(episode)return validatePlan(episode);
 if(!p||typeof p!=='object'||Array.isArray(p)||!OPS.includes(p.op))return p;
 if(p.op==='clarify'||p.op==='unsupported')validatePlan(p);
 // Preserve existing strict future-date and unsupported-domain behavior.
 if(['from','to','other_from','other_to'].some(k=>typeof p[k]==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(p[k])&&p[k]>=asOf))return p;
 const q=String(question||''),norm=normalizeQueryHints(q),cities=detectedCities(q),cue=metricHint(q);
 if(NONHISTORICAL.test(norm))return p.op==='clarify'?{op:'unsupported'}:p;
 const inferred=inferredIntent(q);
 if(p.op==='unsupported'&&inferred==='last_clear_day'&&cities.length)return p;
 const kind=['clarify','unsupported'].includes(p.op)?inferred:p.op;
 // "Where/which city" asks for a ranking rather than an unspecified city.
 const broadRank=inferred==='rank'&&!cities.length;
 if(broadRank&&['rank','clarify','unsupported'].includes(p.op)){
  const metric=cue==='both'?null:cue;
  if(!metric)return clarify('metric');
  const scope=explicitRankScope(q);
  const periods=calendarPeriods(q,asOf);
  const period=periods.length===1?periods[0].period:periods.length?null:bareRankMonth(q,asOf);
  if(period)return {op:'rank',city:scope,metric,direction:MINIMUM.test(q)?'min':'max',...period};
  if(!hasRequestedPeriod(q,asOf))return clarify('period');
  if(p.op==='rank')return {...p,city:scope};
 }
 if(kind&&kind!=='rank'){
  if(!cities.length){if(!inferred&&!ALERT_INTENT.test(q))return {op:'unsupported'};return clarify(kind==='compare'?'cities':'city')}
  if(kind==='compare'){
   if(p.op==='compare'&&p.city!==undefined&&!cities.includes(p.city))return clarify('cities');
   if(p.op==='compare'&&p.other_city!==undefined&&!cities.includes(p.other_city))return clarify('other_city');
   if(cities.length>2)return {op:'unsupported'};
   if(cities.length===1&&['clarify','unsupported'].includes(p.op)&&calendarPeriods(q,asOf).length<2&&!/(?:\d{4}.*\d{4})/u.test(q))return clarify('other_city');
   if(cities.length===1&&p.op==='compare'&&p.city===p.other_city&&p.from===p.other_from&&p.to===p.other_to)return clarify('other_city');
   if(cities.length===1&&p.op==='compare'&&p.other_city===undefined&&!hasRequestedPeriod(q,asOf))return clarify('other_city');
   if(!cue||cue==='both')return clarify('metric');
  }else if(!['clarify','unsupported'].includes(p.op)){
   if(cities.length>1)return {op:'unsupported'};
   if(p.city!==undefined&&!cities.includes(p.city))return clarify('city');
  }
  if(!['clarify','unsupported'].includes(p.op)&&p.city===undefined)return clarify(kind==='compare'?'cities':'city');
 }
 const mandatoryPeriod=['total','compare','rank','extreme_day'].includes(kind);
 if(mandatoryPeriod&&!hasRequestedPeriod(q,asOf))return clarify('period');
 if(!['clarify','unsupported'].includes(p.op)){
  if(p.op==='compare'&&p.other_city===undefined)return clarify('other_city');
  if(['total','compare','rank','extreme_day','weekday_average'].includes(p.op)&&p.metric===undefined)return clarify('metric');
  if(mandatoryPeriod&&p.from===undefined&&p.to===undefined)return clarify('period');
 }
 return p;
}



// Recognize explicit calendar units. Leave weekday, ranking and comparison
// questions with their original handlers.
export function recordIntent(question,asOf){
 const q=String(question).normalize('NFC').toLowerCase().replace(/\[clarification: \w+\]/g,' ');
 if(/most recent|last alert|передостанн|останн[іь]|найдовша тривога|longest alert|загиблих|casualt|fatalit|deaths|порівн|більше ніж/.test(q)||WEEKDAY_QUESTION.test(q)||GEO_RANK.test(q)||COMPARE_INTENT.test(q)||CLEAR_INTENT.test(q)||/вихідн|weekend|середн|average|одн[ауієї]+ тривог|single alert|погода|weather|temperature|температур|опадів|курс валют|збитк|атак|обстріл/.test(q))return null;
 const low=/найспокійніш|найменш|найрідш|найкращ|мінімальн|quietest|calmest|fewest|least|lowest|record low/.test(q);
 const high=/рекорд|найгірш|найбільш|найчастіш|максимальн|найтривожніш|record|worst|most|highest|busiest/.test(q);
 if(!low&&!high)return null;
 if(/(?:найбільш|найменш|most|least)/.test(q)&&!ALERT_INTENT.test(q)&&!detectedCities(q).length)return null;
 const units=[['day','день|дні|дня|добу|доба|day'],['week','тиждень|тижні|тижня|week'],['month','місяць|місяці|місяця|month'],['year','рік|році|року|year']];
 const target=q.replace(/(?:у|в|за)\s+20\d\d\s+(?:році|рік|року)/gu,' ').replace(/(?:минулого року|цього року|last year|this year|last month|минулого місяця)/gu,' ');
 const match=units.flatMap(([unit,re])=>{const m=new RegExp('(?<![\\p{L}])(?:'+re+')(?![\\p{L}])','u').exec(target);return m?[{unit,index:m.index}]:[]}).sort((a,b)=>a.index-b.index);
 let unit=match[0]?.unit;
 if(!unit&&/(?:коли|when)/.test(q)&&ALERT_INTENT.test(q))unit='day';
 if(!unit||(!ALERT_INTENT.test(q)&&!/(?:найспокійніш|найгірш|рекордн|quietest|worst|record)/.test(q)))return null;
 const unsupported={op:'unsupported'};
 if(NONHISTORICAL.test(q)||/зараз|наступн|сьогодні|live|will |prediction|загиб|поран|ignore|інструкц/.test(q))return unsupported;
 const cities=detectedCities(q);
 if(!cities.length)return {op:'clarify',field:'city'};
 if(cities.length>1)return unsupported;
 const dur=/часом під|триваліс|тривалост|час[уом]* під|годин|хвилин|duration|hours|time under|minutes/.test(q);
 const count=/кількістю|кількіс|кількост|число тривог|частіш|частот|alert count|number of|most alerts|fewest alerts|най(?:більше|менше) (?:повітряних )?тривог/.test(q);
 const plan={op:'record',unit,city:cities[0],direction:low?'min':'max',metric:dur?(count?'both':'seconds'):count?'count':'both'};
 const periods=calendarPeriods(q,asOf),years=q.match(/20\d\d/g)||[];
 const months=MONTHS.flatMap((m,i)=>new RegExp('(?<![\\p{L}])(?:'+m+')(?![\\p{L}])','iu').test(q)?[i+1]:[]);
 if(/(?:після|перед|від |починаючи|before|after|since |between|останні |past |last \d)/.test(q)||/\d/.test(q.replace(/20\d\d/g,''))||years.length>1||months.length>1)return unsupported;
 if(periods.length){
  if(periods.length!==1||!periods[0].period||((months.length||years.length)&&periods[0].label!=='named_current_month'))return unsupported;
  return {...plan,...periods[0].period};
 }
 if(months.length||years.length){
  const m=months[0]||1,y=years.length?Number(years[0]):Number(asOf.slice(0,4))-(m>Number(asOf.slice(5,7))?1:0);
  const from=monthStart(y,m),end=new Date(Date.UTC(y,months.length?m:12,0)).toISOString().slice(0,10);
  if(from>=asOf)return unsupported;
  return {...plan,from,to:end>=asOf?iso(dayNum(asOf)-1):end};
 }
 return plan;
}
