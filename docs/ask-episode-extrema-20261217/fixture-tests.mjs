import {pathToFileURL} from 'node:url';
import * as n from './ask-inline-core.mjs';
import * as cal from './ask-inline-calendar.mjs';
const old=await import(pathToFileURL(process.argv[2]).href);
function test(old,n,cal){
let count=0;
const eq=(a,b,label)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error(label+": "+JSON.stringify(a)+" != "+JSON.stringify(b));count++};
const fail=(fn,label)=>{try{fn()}catch(e){if(e.message==="episode_source_unverified"){count++;return}throw e}throw Error("expected error "+label)};
const fixtures=[
["Якою була найкоротша тривога в Києві з початку спостережень?","shortest_alert"],
["Найкоротша повітряна тривога у Києві","shortest_alert"],
["How long was the shortest single air raid alert in Kyiv since records began?","shortest_alert"],
["Какая была самая короткая воздушная тревога в Киеве за все время?","shortest_alert"],
["Najkrótszy alarm w Kijowie od początku obserwacji?","shortest_alert"],
["Nejkratší letecký poplach v Kyjevě od začátku pozorování?","shortest_alert"],
["Kürzester Luftalarm in Kiew seit Beginn der Aufzeichnungen?","shortest_alert"],
["Quelle était l’alerte aérienne la plus courte à Kyiv depuis le début des observations?","shortest_alert"],
["¿Cuál fue la alerta aérea más corta en Kyiv desde el inicio de las observaciones?","shortest_alert"],
["Якою була найдовша тривога в Києві з початку спостережень?","longest_alert"],
["How long was the longest single air raid alert in Kyiv since records began?","longest_alert"],
["Найкоротша тривога","clarify"],
["Найкоротша тривога у Києві у листопаді 2026 року","unsupported"],
["Shortest alert in Kyiv last month","unsupported"],
["Найкоротша та найдовша тривога у Києві","unsupported"],
["Shortest alert in Kyiv and Lviv","unsupported"],
["У якому місті найкоротша тривога?","unsupported"],
["Коли в Києві було найменше тривог? ",null],
["Коли у Києві востаннє був день без тривог?",null],
["How many alerts in Kyiv?",null],
["What is the shortest alert in Kyiv today?","unsupported"]];
for(const [q,expected] of fixtures){const p=cal.episodeExtremumPlan(q,"2026-12-17");eq(p?.op??null,expected,q);if(["longest_alert","shortest_alert"].includes(expected)){eq(p.city,"kyiv",q+" city");eq(cal.guardClarification({op:"unsupported"},q,"2026-12-17"),p,q+" guard")}}
let release="a".repeat(64),idx={meta:{release_manifest_sha256:release,generated_at:"2026-02-04T00:00:00Z"},cities:{kyiv:{start:"2026-01-30",end:"2026-02-02",source_type:"exact_city",counts:[1,1,1,1],daily_total_alert_duration_seconds:[60,120,60,180]}}}
const row=(month,days,starts,hours,max,min)=>({month,days_covered:days,alerts_started:starts,alert_hours:hours,max_duration_min:max,longest_alert_min:max,shortest_alert_seconds:min,completed_positive_alerts:starts});
const derived={meta:{publication_authority:{publication_allowed:true,scope:"PRODUCTION_NEON_GIT_RELEASE",delivery:"site-prod-git",branch_id:"br-bold-mode-b5rub8pq",active_status:"UNKNOWN_UNCERTIFIED",dst_simulation:false,source_fallback:false,release_manifest_sha256:release}},explorations:{meta:{timezone:"Europe/Kyiv",city_count:23},cities:{kyiv:{source_type:"exact_city",coverage_start:"2026-01-30",analysis_end:"2026-02-02",monthly:[row("2026-01",2,2,180/3600,2,60),row("2026-02",2,2,240/3600,3,60)]}}}};
const plan={op:"shortest_alert",city:"kyiv"},long={op:"longest_alert",city:"kyiv"};
eq(n.execute(idx,plan,derived).value,1,"minimum");eq(n.execute(idx,plan,derived).months,["2026-01","2026-02"],"ties");eq(n.execute(idx,plan,derived).uncertain,false,"known");eq(n.execute(idx,long,derived),old.execute(idx,long,derived),"longest parity");
for(const lang of ["uk","en"]){let t=n.formatResult(n.execute(idx,plan,derived),lang,false);eq(t.includes(lang==="uk"?"1 хвилину":"1 minute"),true,lang)}
const clone=()=>JSON.parse(JSON.stringify(derived));
let d=clone();delete d.explorations.cities.kyiv.monthly[0].shortest_alert_seconds;let out=n.execute(idx,plan,d);eq(out.value,null,"missing min");eq(out.unavailable,true,"missing min flag");eq(out.uncertain,true,"missing min report");eq(n.formatResult(out,"uk",false).includes("ще немає мінімальної тривалості"),true,"missing copy");
for(const v of [0,-5,Infinity,121]){d=clone();d.explorations.cities.kyiv.monthly[0].shortest_alert_seconds=v;fail(()=>n.execute(idx,plan,d),"bad min "+v)}
d=clone();d.explorations.cities.kyiv.monthly[0].completed_positive_alerts=1;fail(()=>n.execute(idx,plan,d),"invalid completed count");
d=clone();d.explorations.cities.kyiv.coverage_start="2026-01-29";Object.assign(d.explorations.cities.kyiv.monthly[0],{days_covered:3,alerts_started:3,completed_positive_alerts:3,shortest_alert_seconds:5});out=n.execute(idx,plan,d);eq(out.value,1,"partial minimum known tail");eq(out.uncertain,true,"partial ambiguous");eq(out.confirmedFrom,"2026-02-01","tail start");
d.explorations.cities.kyiv.monthly[0].shortest_alert_seconds=90;eq(n.execute(idx,plan,d).uncertain,false,"partial dominated");
d=clone();d.meta.publication_authority.release_manifest_sha256="b".repeat(64);fail(()=>n.execute(idx,plan,d),"release mismatch");
let zero=JSON.parse(JSON.stringify(idx));zero.cities.kyiv.counts=[0,0,0,0];zero.cities.kyiv.daily_total_alert_duration_seconds=[0,0,0,0];d=clone();d.explorations.cities.kyiv.monthly=[row("2026-01",2,0,0,null,null),row("2026-02",2,0,0,null,null)];out=n.execute(zero,plan,d);eq(out.value,null,"no alerts");eq(out.uncertain,false,"no alerts confirmed");
return {pass:count,example:n.formatResult(n.execute(idx,plan,derived),"uk",false)};

}
console.log(JSON.stringify(test(old,n,cal),null,2));
