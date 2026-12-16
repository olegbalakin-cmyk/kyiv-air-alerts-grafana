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
