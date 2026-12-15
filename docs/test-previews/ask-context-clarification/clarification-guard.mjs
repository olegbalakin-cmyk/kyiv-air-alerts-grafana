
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
export function guardClarification(p,question,asOf){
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

