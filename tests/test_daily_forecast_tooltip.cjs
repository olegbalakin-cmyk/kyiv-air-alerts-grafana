"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const app = fs.readFileSync("kyiv-air-alerts-grafana/pages-preview/app.js", "utf8");

function extract(from, to) {
  const a = app.indexOf(from), b = app.indexOf(to, a + from.length);
  assert(a >= 0 && b > a, from);
  return app.slice(a, b);
}
// Execute the original chart configuration block and its real tooltip callback,
// not a copy of the label implementation. Only the Chart constructor is mocked.
const source = extract("function fmt(", "// Duration data are stored") +
  extract("  const intensityDatasets = [", "  state.charts.cityIntensityChart.$active23Overlay");
function render(period, lang, {forecast = 2.87, fact = 1, open = false, trend = true, explosion = false} = {}) {
  const days = {daily28: 1, calendarWeekly: 7, monthly: 31, quarterly: 92}[period];
  const rows = [{date: "2026-12-16", alerts_per_day: 0, avg_daily_alert_hours: 0},
    {date: "2026-12-17", alerts_per_day: fact, avg_daily_alert_hours: 1}];
  const completionPotential = {days, expectedAlerts: forecast * days, expectedHours: (95/60)*days};
  const completion = trend ? completionPotential : null;
  const active23Overlay = open ? {index: 1, closedHours: 1, provisionalHours: .1, combinedHours: 1.1} : null;
  const sandbox = {period, rows, countRows: rows, intensityHours: [0,1], chartLabels: ["previous","current"],
    completion, completionPotential, active23Overlay, active23AxisForecast: 95/60,
    active23Forecast: open && trend ? 95/60 : null, explosion: explosion ? {strict_daily: {"2026-12-17":1}} : null,
    tr: (uk,en) => lang === "en" ? en : uk, COLORS:["#001122","#003344"], EXPLOSION_COLOR:"#abcdef",
    isPartialPeriod: () => false, partialSegment: () => ({}), dashed: false, TEXT:"white", GRID:"gray",
    state:{charts:{}}, $:()=>null, Chart: class { constructor(_, config) { this.config=config; } },
    partialPeriodBarPlugin:{}, periodForecastDeltaHatchPlugin:{}, active23FinalBarPlugin:{}};
  const chart = vm.runInNewContext(source + "\nstate.charts.cityIntensityChart.config", sandbox);
  const datasets = chart.data.datasets, tooltip = chart.options.plugins.tooltip;
  return {datasets, axis:chart.options.scales.yAlerts.title.text, completion,
    label(index, row=1) {
      const dataset=datasets[index], parsed={y:dataset.data[row]};
      return tooltip.callbacks.label({dataset, datasetIndex:index, dataIndex:row, parsed});
    }, filter:tooltip.filter};
}
for (const lang of ["uk","en"]) {
  const uk=lang==="uk";
  test(lang + ": daily fact, full-day duration and count forecast, raw precision", () => {
    const x=render("daily28",lang,{explosion:true});
    assert.equal(x.label(1),uk?"Тривог: 1":"Alerts: 1");
    assert.equal(x.label(1,0),uk?"Тривог: 0":"Alerts: 0");
    assert.equal(x.label(2),uk?"Прогноз до кінця доби: 3 тривоги":"Forecast by end of day: 3 alerts");
    assert.equal(x.label(0)[1],uk?"Прогноз загальної тривалості за добу: 1 год 35 хв":"Forecast total duration for the day: 1 hr 35 min");
    assert.equal(x.label(3),uk?"З повідомленням про вибухи: 1":"With reported explosions: 1");
    assert.equal(x.axis,uk?"Тривог":"Alerts");
    assert.equal(x.datasets[2].data[1],2.87);
    assert.equal(x.completion.expectedAlerts,2.87);
    assert.equal(x.filter({parsed:{y:null}}),false);
  });
  test(lang + ": open-alert overlay and trend-off", () => {
    const x=render("daily28",lang,{open:true});
    assert.equal(x.label(0)[3],uk?"Прогноз загальної тривалості за добу: 1 год 35 хв":"Forecast total duration for the day: 1 hr 35 min");
    const off=render("daily28",lang,{open:true,trend:false});
    assert.equal(off.label(0).length,3);
    assert.equal(off.datasets.length,2);
    assert.equal(off.label(1),uk?"Тривог: 1":"Alerts: 1");
  });
  test(lang + ": weekly, monthly and quarterly retain two decimals and means", () => {
    for(const period of ["calendarWeekly","monthly","quarterly"]) {
      for(const open of [false,true]) {
        const x=render(period,lang,{forecast:3.53,fact:1.25,open});
        assert.equal(x.label(1),uk?"Тривог / день: 1.25":"Alerts / day: 1.25");
        assert.equal(x.label(2),uk?"Прогноз повного періоду: 3.53 тривог/день":"Full-period forecast: 3.53 alerts/day");
        assert.equal(x.label(0)[open?3:1],uk?"Прогноз середнього за повний період: 1 год 35 хв":"Forecast full-period daily mean: 1 hr 35 min");
        assert.ok(Math.abs(x.datasets[2].data[1]-3.53)<1e-12);
      }
    }
  });
  test(lang + ": rounding and plural forms", () => {
    const cases=[[0.1,0,"тривог"],[.5,1,"тривога"],[1.49,1,"тривога"],[1.5,2,"тривоги"],[3.49,3,"тривоги"],[4.5,5,"тривог"],[11,11,"тривог"],[12,12,"тривог"],[14,14,"тривог"],[21,21,"тривога"],[22,22,"тривоги"],[25,25,"тривог"],[111,111,"тривог"]];
    for(const [forecast,n,word] of cases){
      const x=render("daily28",lang,{forecast});
      assert.equal(x.label(2),uk?`Прогноз до кінця доби: ${n} ${word}`:`Forecast by end of day: ${n} ${n===1?"alert":"alerts"}`);
    }
  });
}
