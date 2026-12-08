/* Replays the real KPI renderer on an immutable 23-city published snapshot. */
"use strict";
const fs = require("node:fs"), vm = require("node:vm"), assert = require("node:assert/strict");
const crypto = require("node:crypto"), path = require("node:path");
const api = require("../kyiv-air-alerts-grafana/pages-preview/kpi-range.js");
const [dashboardPath, derivedPath, outputPath, originalApiPath] = process.argv.slice(2);
assert.ok(dashboardPath && derivedPath, "supply dashboard and same-release derived JSON");
const dashboardBytes = fs.readFileSync(dashboardPath), derivedBytes = fs.readFileSync(derivedPath);
const data = JSON.parse(dashboardBytes), derived = JSON.parse(derivedBytes);
const source = fs.readFileSync("kyiv-air-alerts-grafana/pages-preview/app.js", "utf8");
const marker = "\nif(!canonicalizeLanguagePath()){";
assert.ok(source.includes(marker));
assert.equal(data.meta.publication_authority.publication_allowed, true);
assert.equal(data.meta.publication_authority.release_manifest_sha256,
  derived.meta.publication_authority.release_manifest_sha256);
assert.equal(data.historical_daily_kpi.meta.release_manifest_sha256,
  data.meta.publication_authority.release_manifest_sha256);
const keys = data.multicity_meta.production_city_keys;
assert.equal(keys.length, 23);
const fields = Object.fromEntries(["citySelect","cityPeriod","cityDateFrom","cityDateTo",
  "kpiAlerts","kpiHours","kpiDuration","kpiMaxDay","kpiMaxDayDate","kpiRangeNote"]
  .map(id => [id, {value:"",min:"",max:"",textContent:"",title:"",
    closest(){return {querySelector(){return {textContent:""};}};}}]));
const context = {Date,Intl,URLSearchParams,console,window:{KpiRange:api},
  location:{search:"?lang=uk"},localStorage:{getItem(){return null;}},
  document:{getElementById(id){return fields[id] || null;}}};
vm.createContext(context);
vm.runInContext(source.slice(0, source.indexOf(marker)), context);
const run = expression => vm.runInContext(expression, context);
context.data = data; context.envelope = derived.explorations.daily28_current;
run("state.data=data;state.historicalDaily=data.historical_daily_kpi");
const today = context.envelope.meta.current_day;
assert.equal(run("mergeCurrentDayDaily28(state.data.cities,envelope,'" + today + "')"), true);
const report = {schema:"kpi-month-tail-snapshot-proof-v1",
  generation:data.meta.generated_at, release_manifest_sha256:data.meta.publication_authority.release_manifest_sha256,
  dashboard_sha256:crypto.createHash("sha256").update(dashboardBytes).digest("hex"),
  derived_sha256:crypto.createHash("sha256").update(derivedBytes).digest("hex"),
  cases:0, cities:[], source_day:today, original_all_history_failures:0};
const original = originalApiPath ? require(path.resolve(originalApiPath)) : null;
for (const key of keys) {
  const city = data.cities[key], history = data.historical_daily_kpi.cities[key];
  const from = city.monthly.find(row => row.is_partial_period !== true).month + "-01";
  const month = today.slice(0,7) + "-01";
  const bounds = [[from,today,"monthly"],[from,today,"allTime"],
    [month,today,"monthly"],[month,month.slice(0,7)+"-02","monthly"],
    [city.daily28[0].date,today,"daily28"],[from,history.end,"monthly"]];
  if (original) {
    const before = original.preciseHistoricalKpis(city,history,from,today) || original.calculate(city,from,today);
    if (!before.complete) report.original_all_history_failures++;
  }
  for (const language of ["uk","en"]) for (const [a,b,period] of bounds) {
    context.key=key; context.from=a; context.to=b; context.period=period; context.language=language;
    run("currentLanguage=language;renderSelectedCityKpis(state.data.cities[key],key,from,to,period)");
    const result = run("state.lastCityKpi");
    assert.equal(result.complete,true,key+" "+language+" "+a+".."+b);
    for (const field of ["kpiAlerts","kpiHours"]) assert.notEqual(fields[field].textContent,"—",key+" "+field);
    if(result.avgDuration != null) assert.notEqual(fields.kpiDuration.textContent,"—");
    if(result.maxDay != null) assert.notEqual(fields.kpiMaxDay.textContent,"—");
    assert.doesNotMatch(fields.kpiRangeNote.textContent,/Бракує|Insufficient/);
    const last = city.daily28.at(-1);
    let count=0, seconds=0, started=0;
    for (let day=a;day<=b;day=new Date(Date.parse(day)+86400000).toISOString().slice(0,10)) {
      if(day<history.start) {
        const row=city.monthly.find(r=>r.month===day.slice(0,7));
        assert.equal(day,row.month+"-01");
        count+=row.alerts_started; seconds+=row.total_alert_duration_seconds;
        started+=row.alerts_started*row.avg_alert_duration_min*60;
        day=api.monthEnd(row.month); continue;
      }
      if (day<=history.end) {
        const i=Math.round((Date.parse(day)-Date.parse(history.start))/86400000);
        count+=history.counts[i]; seconds+=history.daily_total_alert_duration_seconds[i];
        started+=history.daily_started_alert_duration_seconds[i];
      } else {
        assert.equal(day,last.date); count+=last.alerts_started;
        seconds+=last.total_alert_duration_hours*3600;
        started+=last.alerts_started*(last.avg_active_alert_duration_minutes ?? last.avg_alert_duration_minutes)*60;
      }
    }
    assert.equal(result.alerts,count);
    assert.ok(Math.abs(result.hours-seconds/3600)<(result.hasMonthly?result.usedDays*0.0005+1e-8:1e-8));
    if(count) assert.ok(Math.abs(result.avgDuration-started/60/count)<(result.hasMonthly?0.00050001:1e-8));
    report.cases++;
  }
  const r=api.preciseHistoricalKpis(city,history,from,today) || api.calculate(city,from,today,history);
  report.cities.push({city:key,from,to:today,alerts:r.alerts,hours:r.hours,avg_duration_min:r.avgDuration,max_day:r.maxDay,has_monthly:r.hasMonthly});
  if(original) assert.deepEqual(api.preciseHistoricalKpis(city,history,city.daily28[0].date,today),
    original.preciseHistoricalKpis(city,history,city.daily28[0].date,today),key+" recent results changed");
}
if(original) assert.equal(report.original_all_history_failures,23);
report.status="PASS";
if(outputPath) fs.writeFileSync(outputPath,JSON.stringify(report,null,2)+"\n");
console.log(JSON.stringify({status:report.status,cities:report.cities.length,cases:report.cases,
  original_all_history_failures:report.original_all_history_failures,kyiv:report.cities.find(c=>c.city==="kyiv")}));
