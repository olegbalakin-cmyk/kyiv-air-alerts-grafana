import fs from 'node:fs';
import assert from 'node:assert/strict';
import * as n from './ask-inline-core.mjs';
import * as old from './baseline-core.mjs';
import {episodeExtremumPlan} from './ask-inline-calendar.mjs';
const [dashboard,raw,augmented]=process.argv.slice(2).map(p=>JSON.parse(fs.readFileSync(p,'utf8')));
const idx=n.fromDashboard(dashboard), ops=['shortest_alert','longest_alert','first_alert','last_alert'];
let actual=0,parity=0;
for(const city of Object.keys(n.CITIES)){
 const witness=augmented.episode_records.cities[city];
 const prior=old.execute(idx,{op:'longest_alert',city},raw),next=n.execute(idx,{op:'longest_alert',city},augmented);
 assert.ok(next.verifiedEpisode&&!next.uncertain);
 // The old answer may be uncertain on an excluded initial partial day; all
 // other maxima must match exactly to the former milliminute precision.
 if(!prior.uncertain&&prior.value!==null){assert.ok(Math.abs(next.record.duration_seconds-prior.value*60)<=0.0301,city);parity++}
 for(const op of ops){
  const r=n.execute(idx,{op,city},augmented);assert.equal(r.verifiedEpisode,true);assert.equal(r.uncertain,false);assert.deepEqual(r.record,witness[op.replace('_alert','')]);
  for(const lang of ['uk','en']){const txt=n.formatResult(r,lang,false);assert.ok(txt.includes(lang==='uk'?'Верифікована історія:':'Verified history:'));assert.ok(txt.includes(lang==='uk'?'завершен':'completed'));assert.ok(txt.length>80);actual++}
 }
}
const plans=[
 ['Коли була перша тривога в Києві з початку спостережень?','first_alert'],['Коли була остання тривога в Києві?','last_alert'],['Коли в Києві востаннє була повітряна тривога?','last_alert'],
 ['When was the first air raid alert in Kyiv since records began?','first_alert'],['When was the last air raid alert in Kyiv?','last_alert'],['When was the most recent single air raid alert in Kyiv?','last_alert'],
 ['Когда была первая воздушная тревога в Киеве?','first_alert'],['Когда была последняя тревога в Киеве?','last_alert'],
 ['Pierwszy alarm w Kijowie?','first_alert'],['Ostatni alarm w Kijowie?','last_alert'],
 ['První letecký poplach v Kyjevě?','first_alert'],['Poslední poplach v Kyjevě?','last_alert'],
 ['Erster Luftalarm in Kiew?','first_alert'],['Letzter Luftalarm in Kiew?','last_alert'],
 ['Première alerte aérienne à Kyiv?','first_alert'],['Dernière alerte aérienne à Kyiv?','last_alert'],
 ['Primera alerta aérea en Kyiv?','first_alert'],['Última alerta aérea en Kyiv?','last_alert'],
 ['Перша тривога','clarify'],['Last alert in Kyiv last month','unsupported'],['Остання тривога у Києві сьогодні','unsupported'],['Перша та остання тривога у Києві','unsupported'],['First and last alert in Kyiv','unsupported'],['Остання тривога у Києві та Львові','unsupported'],['Коли був останній день без тривог у Києві?',null],['Last alert-free day in Kyiv?',null]
];
for(const [q,op] of plans){const p=episodeExtremumPlan(q,'2026-12-18');assert.equal(p?.op??null,op,q);if(ops.includes(op))assert.equal(p.city,'kyiv',q)}
for(const mutate of [d=>d.episode_records.meta.source_ref='wrong',d=>d.episode_records.meta.city_count=22,d=>delete d.episode_records.cities.lviv,d=>d.episode_records.cities.kyiv.from='2022-01-01',d=>d.episode_records.cities.kyiv.completed_count++,d=>d.episode_records.cities.kyiv.shortest.duration_seconds=0,d=>d.episode_records.cities.kyiv.last.start_utc='2022-02-24T00:00:00Z',d=>d.meta.publication_authority.release_manifest_sha256='0'.repeat(64)]){
 const d=structuredClone(augmented);mutate(d);assert.throws(()=>n.execute(idx,{op:'shortest_alert',city:'kyiv'},d),/episode_source_unverified/)
}
for(const op of ['first_alert','last_alert']){const r=n.execute(idx,{op,city:'kyiv'},raw);assert.equal(r.unavailable,true);assert.equal(r.uncertain,true)}
assert.equal(actual,184);assert.ok(parity>0);
console.log('ACTUAL_23_CITY_RECORDS_PASS',JSON.stringify({answer_checks:actual,previous_max_parity:parity,first_last_intents:plans.length,negative_contract_tests:8,missing_sidecar:2}));
