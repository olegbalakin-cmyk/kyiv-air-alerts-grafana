import fs from 'node:fs';import assert from 'node:assert/strict';import {CITIES,fromDashboard,execute,formatResult,formatSource,formatDataError,elapsedPeriodSeconds,readableDate} from './core.mjs';
const idx=fromDashboard(JSON.parse(fs.readFileSync(process.argv[2],'utf8')));const cases=JSON.parse(fs.readFileSync(new URL('./model-cases.json',import.meta.url)));let checks=0;
function check(v,message){assert.ok(v,message);checks++}function matches(v,pattern){assert.match(v,pattern);checks++}
const format=(p,l='uk')=>formatResult(execute(idx,p),l,false);
const total={op:'total',city:'kyiv',metric:'count',from:'2026-10-01',to:'2026-10-31'};
const uk=format(total),en=format(total,'en');
matches(uk,/У жовтні 2026 року у Києві почалося 224 повітряні тривоги/);
matches(uk,/195 годин 53 хвилини/);matches(uk,/26,3%/);matches(en,/224 air raid alerts started/);matches(en,/195 hours 53 minutes/);
check(!uk.includes('Дані сформовано'));matches(formatSource(idx.meta.generated_at),/14 грудня 2026 року/);
assert.equal(elapsedPeriodSeconds('2026-10-25','2026-10-25'),90000);checks++;
assert.equal(elapsedPeriodSeconds('2026-03-29','2026-03-29'),82800);checks++;
const comparison={op:'compare',city:'odesa',metric:'seconds',from:'2026-12-01',to:'2026-12-13',other_city:'kyiv',other_from:'2026-12-01',other_to:'2026-12-13'};
const cmp=format(comparison);matches(cmp,/З 1 до 13 грудня 2026 року більше часу під тривогою було у Києві, ніж в Одесі/);matches(cmp,/15 годин 41 хвилину/);matches(cmp,/43,2% більше/);matches(cmp,/Київ: 51 год 58 хв/);matches(cmp,/Одеса \(дані району\): 36 год 17 хв/);
const result=execute(idx,comparison),reversed=execute(idx,{...comparison,city:'kyiv',other_city:'odesa'});assert.equal(formatResult(result,'uk',false),formatResult(reversed,'uk',false));checks++;
const both={...result,summary:{...result.summary,seconds:0},other:{...result.other,seconds:0},delta:0,percent:null};matches(formatResult(both,'en',false),/was the same: 0 minutes/);
const zero={...result,summary:{...result.summary,seconds:0},delta:-result.other.seconds,percent:-100};check(!formatResult(zero,'en',false).includes('%'));
for(const [count,verb,noun] of [[1,'почалася','повітряна тривога'],[2,'почалося','повітряні тривоги'],[5,'почалося','повітряних тривог'],[11,'почалося','повітряних тривог'],[21,'почалася','повітряна тривога'],[22,'почалося','повітряні тривоги']]){
 const s=execute(idx,total);s.summary={...s.summary,count,seconds:0};matches(formatResult(s,'uk',false),new RegExp(verb+' '+count+' '+noun))}
const noStarts=execute(idx,total);noStarts.summary={...noStarts.summary,count:0,seconds:20};matches(formatResult(noStarts,'uk',false),/20 секунд/);matches(formatResult(noStarts,'uk',false),/не почалося жодної/);matches(formatResult(noStarts,'uk',false),/попереднього періоду/);
for(const city of Object.keys(CITIES)){const p={op:'last_clear_day',city},a=execute(idx,p);for(const l of ['uk','en']){const s=formatResult(a,l,false);check(s.includes(readableDate(a.summary.to,l)),city+' coverage');check(!/undefined|NaN|Infinity/.test(s));if(a.summary.scope==='raion_proxy')matches(s,l==='uk'?/дані району/:/District-level data/)}} 
let covered=0,uncovered=0;for(const c of cases){let result;try{result=execute(idx,c.expected)}catch(e){if(!String(e.message).startsWith('coverage_gap:'))throw e;uncovered++;for(const l of ['uk','en'])check(formatDataError(e,l).length>20);continue}for(const l of ['uk','en']){const before=JSON.stringify(result);const rendered=formatResult(result,l,false);check(rendered.length>20,c.id+' '+l);check(!/undefined|NaN|Infinity/.test(rendered));assert.equal(JSON.stringify(result),before);checks++;}covered++}
const rank=execute(idx,{op:'rank',city:'all',metric:'seconds',direction:'min',from:'2026-10-01',to:'2026-10-31'});matches(formatResult(rank,'uk',false),/23 міст/);check(formatResult(rank,'uk',false).includes('сигнали окупаційної адміністрації'));
const tied={...rank,rows:rank.rows.map(s=>({...s,seconds:0}))};check(formatResult(tied,'en',false).split('\n').filter(l=>l.startsWith('1. ')).length===23,'rank ties share position');
console.log('NATURAL_RENDERER_PASS '+JSON.stringify({checks,covered,uncovered,modelCalls:0}));
