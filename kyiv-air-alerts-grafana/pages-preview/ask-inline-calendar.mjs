// Relative dates are calculated independently of the LLM, in Europe/Kyiv calendar days.
import {dayNum,iso,normalizeQueryHints} from './ask-inline-core.mjs?v=20261215-multilingual1';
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
 if(!found.length||plan.op==='unsupported')return plan;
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
 if(plan.op==='unsupported')return plan;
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
