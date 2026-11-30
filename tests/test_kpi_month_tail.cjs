/* Late-month KPI coverage: certified partial months and missing-day rejection. */
"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const kpi = require("../kyiv-air-alerts-grafana/pages-preview/kpi-range.js");
const app = fs.readFileSync("kyiv-air-alerts-grafana/pages-preview/app.js", "utf8");
const add = (day, n) => new Date(Date.parse(day + "T00:00:00Z") + n * 86400000).toISOString().slice(0, 10);
const span = (a, b) => Math.round((Date.parse(b) - Date.parse(a)) / 86400000) + 1;
const round3 = n => Number(n.toFixed(3));

function fixture(end = "2026-11-29") {
  const start = end.slice(0, 7) + "-01", n = span(start, end);
  const counts = Array.from({length:n}, (_, i) => i % 5 + 1);
  const time = counts.map((c, i) => c * 901 + i * 13);
  const started = counts.map((c, i) => c * 1201 + i * 7);
  const sum = a => a.reduce((s, v) => s + v, 0);
  const rows = counts.map((c, i) => ({date:add(start, i), alerts_started:c,
    total_alert_duration_hours:round3(time[i] / 3600),
    avg_alert_duration_minutes:round3(started[i] / c / 60)}));
  const month = {month:start.slice(0, 7), is_partial_period:true, partial_through:end,
    alerts_started:sum(counts), total_alert_duration_seconds:sum(time),
    avg_daily_alert_hours:round3(sum(time) / n / 3600),
    avg_alert_duration_min:round3(sum(started) / sum(counts) / 60)};
  const history = {status:"verified", start, end, counts,
    daily_total_alert_duration_seconds:time, daily_started_alert_duration_seconds:started,
    verified_metric_months:[], verified_metric_days:rows.slice(-27).map(r => r.date)};
  return {city:{monthly:[month],daily28:rows.slice(-27)}, history,
    alerts:sum(counts), seconds:sum(time), started:sum(started)};
}

for (const end of ["2026-11-29", "2026-11-30", "2026-12-30", "2026-12-31", "2027-02-28", "2028-02-29"]) {
  test("exact month-to-date metrics through " + end, () => {
    const f = fixture(end);
    const r = kpi.preciseHistoricalKpis(f.city, f.history, f.history.start, end);
    assert.ok(r?.complete, "old days must remain covered after leaving the 28-day view");
    assert.equal(r.alerts, f.alerts);
    assert.equal(r.hours, f.seconds / 3600);
    assert.equal(r.avgDuration, f.started / 60 / f.alerts);
    assert.equal(r.maxDay, Math.max(...f.history.counts));
    const early = kpi.preciseHistoricalKpis(f.city, f.history, f.history.start, add(f.history.start, 1));
    assert.equal(early.alerts, f.history.counts[0] + f.history.counts[1]);
  });
}

test("current observed day extends the certified month once", () => {
  const f = fixture();
  f.city.daily28.push({date:"2026-11-30", alerts_started:2, total_alert_duration_hours:0.75,
    avg_alert_duration_minutes:22.5, avg_active_alert_duration_minutes:22.5,
    is_partial_period:true,partial_through:"2026-11-30T07:00:00+02:00"});
  const r = kpi.preciseHistoricalKpis(f.city, f.history, "2026-11-01", "2026-11-30");
  assert.ok(r?.complete);
  assert.equal(r.alerts, f.alerts + 2);
  assert.equal(r.hours, (f.seconds + 2700) / 3600);
  assert.equal(r.avgDuration, (f.started + 2700) / 60 / (f.alerts + 2));
  assert.equal(r.partialThrough, "2026-11-30T07:00:00+02:00");
});

test("older monthly-only coverage joins the certified prefix without dropping its first day", () => {
  const f = fixture();
  f.city.monthly.unshift({month:"2026-10",alerts_started:31,
    avg_daily_alert_hours:1,avg_alert_duration_min:30});
  assert.equal(kpi.preciseHistoricalKpis(f.city,f.history,"2026-10-01","2026-11-29"),null);
  const r=kpi.calculate(f.city,"2026-10-01","2026-11-29",f.history);
  assert.equal(r.complete,true); assert.equal(r.alerts,31+f.alerts);
  assert.equal(r.hours,31+f.seconds/3600); assert.equal(r.usedDays,60);
  assert.equal(r.hasMonthly,true); assert.equal(r.maxDay,null);
  assert.equal(kpi.calculate(f.city,"2026-10-01","2026-11-29").complete,false);
});

const invalid = {
  "missing monthly record": f => { f.city.monthly = []; },
  "duplicate monthly record": f => { f.city.monthly.push({...f.city.monthly[0]}); },
  "wrong partial-through day": f => { f.city.monthly[0].partial_through = "2026-11-28"; },
  "wrong start count": f => { f.city.monthly[0].alerts_started++; },
  "wrong elapsed seconds": f => { f.city.monthly[0].total_alert_duration_seconds++; },
  "wrong rounded daily hours": f => { f.city.monthly[0].avg_daily_alert_hours += 0.001; },
  "wrong rounded duration": f => { f.city.monthly[0].avg_alert_duration_min += 0.001; },
  "missing seconds aggregate": f => { delete f.city.monthly[0].total_alert_duration_seconds; },
  "missing daily metric": f => { f.history.daily_total_alert_duration_seconds[0] = null; },
  "negative daily metric": f => { f.history.daily_started_alert_duration_seconds[0] = -1; },
  "missing array entry": f => { f.history.counts.pop(); },
  "uncertified unrelated old month": f => { f.city.monthly[0].month = "2026-10"; }
};
for (const [name, mutate] of Object.entries(invalid)) {
  test(name + " keeps the missing prefix unavailable", () => {
    const f = fixture(); mutate(f);
    assert.equal(kpi.preciseHistoricalKpis(f.city, f.history, "2026-11-01", "2026-11-29"), null);
    assert.equal(kpi.calculate(f.city,"2026-11-01","2026-11-29",f.history).complete,false);
  });
}
test("a genuinely absent current day is not filled with zero", () => {
  const f = fixture();
  assert.equal(kpi.preciseHistoricalKpis(f.city, f.history, "2026-11-01", "2026-11-30"), null);
});
test("a partially covered first month cannot certify dates before coverage", () => {
  const f = fixture();
  f.history.start = "2026-11-02";
  for (const key of ["counts", "daily_total_alert_duration_seconds", "daily_started_alert_duration_seconds"]) f.history[key].shift();
  assert.equal(kpi.preciseHistoricalKpis(f.city, f.history, "2026-11-02", "2026-11-29"), null);
});
test("zero-start prefix preserves undefined mean and actual elapsed time", () => {
  const f = fixture();
  f.history.counts.fill(0); f.history.daily_started_alert_duration_seconds.fill(0);
  f.city.daily28.forEach(row => { row.alerts_started = 0; row.avg_alert_duration_minutes = null; });
  f.city.monthly[0].alerts_started = 0; f.city.monthly[0].avg_alert_duration_min = null;
  const r = kpi.preciseHistoricalKpis(f.city, f.history, "2026-11-01", "2026-11-29");
  assert.ok(r?.complete); assert.equal(r.alerts, 0); assert.equal(r.avgDuration, null);
  assert.equal(r.hours, f.seconds / 3600);
});
test("the actual KPI renderer and CSV state receive the repaired metrics in both languages", () => {
  const f = fixture(), fields = {};
  for (const id of ["kpiAlerts","kpiHours","kpiDuration","kpiMaxDay","kpiMaxDayDate","kpiRangeNote"]) fields[id] = {textContent:""};
  const start = app.indexOf("function renderSelectedCityKpis("), end = app.indexOf("\nfunction renderCity()", start);
  assert.ok(start > 0 && end > start);
  for (const english of [false,true]) {
    const state = {historicalDaily:{cities:{kyiv:f.history}}};
    const context = {state,window:{KpiRange:kpi},fields,
      $:id=>fields[id],tr:(uk,en)=>english?en:uk,setKpiLabel(){},fmt:String,
      formatDurationHours:String,formatDurationMinutes:String};
    vm.createContext(context);
    vm.runInContext(app.slice(start,end),context);
    context.city=f.city;
    vm.runInContext("renderSelectedCityKpis(city,'kyiv','2026-11-01','2026-11-29','monthly')",context);
    assert.equal(state.lastCityKpi.complete,true);
    assert.equal(state.lastCityKpi.alerts,f.alerts);
    assert.equal(fields.kpiAlerts.textContent,String(f.alerts));
    assert.notEqual(fields.kpiHours.textContent,"—");
    assert.notEqual(fields.kpiDuration.textContent,"—");
    assert.notEqual(fields.kpiMaxDay.textContent,"—");
    assert.doesNotMatch(fields.kpiRangeNote.textContent,/Бракує|Insufficient/);
  }
});
