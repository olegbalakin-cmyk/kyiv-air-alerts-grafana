import {detectedCities,execute,dayNum,iso} from './latest/worker/core.mjs'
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
export function annual(values,filter){
 const sum=values.reduce((a,b)=>a+b,0)
 if(filter==='mean150'&&!sum)return 'undefined_ratio'
 return values.flatMap((x,i)=>{
 const v=values[i-1]
 const ok=filter==='mean150'?2*x*values.length>=3*sum:v>0&&(filter==='half'?2*x===v:filter==='twice'?x===2*v:x>=2*v)
 return ok?[i+1]:[]
 })
}
export function interpret(question,plan,idx){
 const q=question.toLowerCase(),cities=detectedCities(q)
 if(/ночей|nights|tomorrow|відбоїв|окрема тривога|до \d+ ранку|між тривогами|област/.test(q))return 'unsupported'
 if(/\b20\d{2}-(?:00|1[3-9]|[2-9]\d)\b/.test(q))return 'invalid_date'
 if(!cities.length)return 'city'
 const correction=/не (?:в|у) .+?, а (?:в|у) /.test(q)
 const joint=cities.length===2&&/без тривог, а (в|у) .+ з тривогами/.test(q)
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
