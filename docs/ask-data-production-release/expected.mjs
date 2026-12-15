import fs from 'node:fs';import assert from 'node:assert/strict';import {pathToFileURL} from 'node:url';
const [site,data,out]=process.argv.slice(2);const core=await import(pathToFileURL(site+'/ask-inline-core.mjs'));const {fitOpenPeriods}=await import(pathToFileURL(site+'/ask-inline-calendar.mjs'));
const idx=core.fromDashboard(JSON.parse(fs.readFileSync(data,'utf8')));assert.equal(Object.keys(idx.cities).length,23);
const date='2026-12-15',oct={op:'total',city:'kyiv',metric:'count',from:'2026-10-01',to:'2026-10-31'},month={...oct,from:'2026-12-01',to:'2026-12-14'};
const output={};for(const lang of ['uk','en']){const q=lang==='uk'?'Скільки повітряних тривог почалося в Києві у грудні 2026 року?':'How many alerts began in Kyiv in December 2026?';const p=fitOpenPeriods(month,q,date,idx);output[lang]={october:core.formatResult(core.execute(idx,oct),lang,false),month:core.formatResult(core.execute(idx,p),lang,false),source:core.formatSource(idx.meta.generated_at,lang)}}
fs.writeFileSync(out,JSON.stringify(output));console.log('ASK_CURRENT_DATA_23_PASS',idx.meta.generated_at,output.uk.month);
