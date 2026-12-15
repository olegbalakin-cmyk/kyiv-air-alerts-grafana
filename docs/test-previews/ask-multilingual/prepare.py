"""Assemble from the accepted diagnostic checkpoint; no production files changed."""
import shutil,subprocess,sys
from pathlib import Path
src=Path(__file__).resolve().parent
dst=Path(sys.argv[1])
subprocess.run([sys.executable,str(src.parent/'ask-diagnostics/prepare.py'),str(dst)],check=True)
def patch(file,a,b):
 p=dst/file;s=p.read_text();assert s.count(a)==1,(file,a[:80],s.count(a));p.write_text(s.replace(a,b))
# Shared code is embedded into the existing core module, avoiding another
# browser/Worker dependency or a change to the answer schema.
p=dst/'core.mjs';p.write_text(p.read_text()+'\n'+(src/'hints.mjs').read_text())
patch('core.mjs',"const q=String(question||'').normalize('NFC').toLowerCase().replace(/[’‘ʼ]/g,\"'\");","const q=normalizeQueryHints(question).toLowerCase();")
patch('core.mjs','const q=String(question).toLowerCase();','const q=normalizeQueryHints(question).toLowerCase();')
patch('calendar.mjs',"import {dayNum,iso} from './core.mjs';","import {dayNum,iso,normalizeQueryHints} from './core.mjs';")
patch('calendar.mjs','export function calendarPeriods(question,asOf){','export function calendarPeriods(question,asOf){\n question=normalizeQueryHints(question);')
patch('calendar.mjs','export function calendarPlanGuard(plan,question,asOf){','export function calendarPlanGuard(plan,question,asOf){\n question=normalizeQueryHints(question);')
patch('interpreter.mjs','You are a parser of Ukrainian and English questions about HISTORICAL air-raid alert statistics.','You are a multilingual parser of questions about HISTORICAL air-raid alert statistics. Accept Ukrainian, English, Polish, Czech, German, French, Spanish, Russian and any other language you can reliably understand. Recognize local names and inflections of the same tracked Ukrainian cities (e.g. Kijów, Kyjev, Kiew, Kiev, Kyiv and Київ/Киев all refer to kyiv). Interpret the original question in its own language; output the same exact language-independent JSON schema, never translated city keys or prose. If meaning, dates, ordering or city are uncertain, output unsupported; never guess. The site separately renders answers in Ukrainian or English.')
# Regardless of the language, never accept a dated plan extending into today
# or the future. Preserve unbounded clear-day/longest-alert queries.
patch('interpreter.mjs','return calendarPlanGuard(guardClearOrdinal(validatePlan(JSON.parse(raw.trim())),question),question,asOf);',"""const plan=calendarPlanGuard(guardClearOrdinal(validatePlan(JSON.parse(raw.trim())),question),question,asOf);
 if(['from','to','other_from','other_to'].some(k=>typeof plan[k]==='string'&&plan[k]>=asOf))return {op:'unsupported'};
 return plan;""")
# Exact old preview byte preservation is checked before modifying files.
patch('preserve.py','16876627606','16881610347')
for f in ('cases.mjs','multilingual-test.mjs','multilingual-model-test.mjs','patch-multilingual.py'):
 shutil.copy2(src/f,dst/f)
# Add browser parity checks in all four existing language/viewport combinations.
patch('browser.mjs',"results.push({lang,viewport:tag,reports:12,votes:2,status:'PASS'});","""await ask('Kiedy był przedostatni dzień bez alarmów lotniczych w Kijowie?','ordinal_wrong');await expectReport(13,'answered');ok((await page.locator('#askInlineAnswer').innerText()).includes(date(expected.days[1])));
  await ask('Wann war der drittletzte Tag ohne Luftalarm in Kiew?','ordinal_wrong');await expectReport(14,'answered');ok((await page.locator('#askInlineAnswer').innerText()).includes(date(expected.days[2])));
  await ask('¿Cuántas alertas aéreas hubo en Kiev en octubre de 2026?','normal');await expectReport(15,'answered');ok((await page.locator('#askInlineAnswer').innerText()).includes('224'));
  results.push({lang,viewport:tag,reports:15,votes:2,status:'PASS'});""")
print('ASK_MULTILINGUAL_CANDIDATE_PREPARED')
