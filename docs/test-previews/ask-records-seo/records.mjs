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
