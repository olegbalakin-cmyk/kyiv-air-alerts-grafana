"""Build a test-only candidate from the accepted multilingual source."""
import hashlib,json,shutil,subprocess,sys
from pathlib import Path
src=Path(__file__).resolve().parent
dst,proof=map(Path,sys.argv[1:3])
subprocess.run([sys.executable,str(src.parent/'ask-multilingual/prepare.py'),str(dst)],check=True)
receipt=json.loads(proof.read_text())
assert receipt["status"]=="PASS" and receipt["worker"]=="air-alerts-ask-journal-prod"
assert {f:hashlib.sha256((dst/f).read_bytes()).hexdigest() for f in receipt["moduleSHA256"]}==receipt["moduleSHA256"],"Accepted production module mismatch"
def change(file,a,b):
 p=dst/file;s=p.read_text();assert s.count(a)==1,(file,a[:80],s.count(a));p.write_text(s.replace(a,b))
change('core.mjs','if(!latest||p.from!==undefined)dayNum(p.from);if(!latest||p.to!==undefined)dayNum(p.to);','const optionalDates=latest||p.op==="weekday_average";if(p.op==="weekday_average"&&((p.from===undefined)!==(p.to===undefined)))fail("invalid_date");if(!optionalDates||p.from!==undefined)dayNum(p.from);if(!optionalDates||p.to!==undefined)dayNum(p.to);')
change('core.mjs','return {...result,summary,groups}}','return {...result,summary,groups,allHistory:p.from===undefined&&p.to===undefined}}')
change('core.mjs','const eligible=r.groups.filter(g=>g.value!==null);const best=Math.max(...eligible.map(g=>g.value)),leaders=eligible.filter(g=>g.value===best).map(g=>days[g.weekday]);','''const eligible=r.groups.filter(g=>g.value!==null);const best=Math.max(...eligible.map(g=>g.value)),worst=Math.min(...eligible.map(g=>g.value)),leaders=eligible.filter(g=>g.value===best).map(g=>days[g.weekday]),lowest=eligible.filter(g=>g.value===worst).map(g=>days[g.weekday]);
  const period=r.allHistory?(uk?"За всю доступну історію ("+readableRange(s.from,s.to,true)+")":"Across the full available history ("+readableRange(s.from,s.to,false)+")"):capital(periodPhrase(s,uk));''')
change('core.mjs','out=capital(periodPhrase(s,uk))+" "+loc(s.city,uk)+(uk?" найвищий середній показник ("+metricTitle+") припадав на такі дні тижня: ":" the highest average "+metricTitle+" occurred on: ")+leaders.join(", ")+".";','''out=period+" "+loc(s.city,uk)+(uk?" найвищий середній показник ("+metricTitle+") припадав на такі дні тижня: ":" the highest average "+metricTitle+" occurred on: ")+leaders.join(", ")+".";
  out+="\\n"+(uk?"Найнижчий середній показник: ":"Lowest average: ")+lowest.join(", ")+".";''')
change('core.mjs','Спробуйте уточнити місто, період і показник.','Уточніть місто та показник (кількість тривог або час під тривогою). Якщо важливий конкретний період, зазначте його.')
change('core.mjs','Try specifying the city, period and metric.','Specify the city and metric (alert count or time under alert). Include a period if you need a specific range.')
# The original wording goes to the model. The guard independently limits
# unbounded weekday plans to recognizable date-free weekday questions.
p=dst/'calendar.mjs'
with p.open('a') as f:f.write('\n'+(src/'weekday-guard.mjs').read_text())
change('calendar.mjs','export function fitOpenPeriods(plan,question,asOf,idx){','export function fitOpenPeriods(plan,question,asOf,idx){\n plan=guardWeekdayRange(plan,question,asOf);')
change('interpreter.mjs','import {calendarPeriods,calendarPlanGuard}', 'import {calendarPeriods,calendarPlanGuard,guardWeekdayRange}')
change('interpreter.mjs','except from/to and ordinal in the two last_clear operations.','except from/to and ordinal in the two last_clear operations, and from/to (both or neither) for weekday_average. For weekday_average when the question has no time period, OMIT both from and to: the application will use the complete verified daily history of the specified city. Never invent dates. If a period is stated, include both dates.')
change('interpreter.mjs','weekday_average means mean per calendar day grouped by weekday.','weekday_average means mean per calendar day grouped by weekday (all seven days, including Saturday and Sunday). For a question about which day of the week has the most/fewest alerts in a specified city, use weekday_average with metric count; for longest/shortest total time under alert use seconds. In the air-alert statistics site context, a clear weekday question asking which day has the most in a specified city without naming another metric means alert count. If the city or requested metric is genuinely ambiguous, return unsupported and never invent a city.')
change('interpreter.mjs','const plan=calendarPlanGuard(guardClearOrdinal(validatePlan(JSON.parse(raw.trim())),question),question,asOf);','const plan=calendarPlanGuard(guardWeekdayRange(guardClearOrdinal(validatePlan(JSON.parse(raw.trim())),question),question,asOf),question,asOf);')
# Allowlist error categories; never store the raw model output or exception.
p=dst/'attempts.mjs'
with p.open('a') as f:f.write('\n'+(src/'failure-codes.mjs').read_text())
change('attempts.mjs','stage,receipt,now=Date.now()){','stage,receipt,now=Date.now(),failureCode=null){')
change('attempts.mjs','const x=await env.ASK_JOURNAL.prepare("UPDATE ask_attempts SET stage=?,finished_at=?,receipt_hash=? WHERE request_id=? AND stage=\'accepted\'").bind(stage,now,hash,id).run();','''let x=null;
  if(stage==='invalid_plan'&&PLAN_FAILURE_CODES.has(failureCode)){
   // Backward-compatible if an operator has not yet applied the nullable column.
   try{x=await env.ASK_JOURNAL.prepare("UPDATE ask_attempts SET stage=?,finished_at=?,receipt_hash=?,failure_code=? WHERE request_id=? AND stage='accepted'").bind(stage,now,hash,failureCode,id).run()}catch{}
  }
  if(!x||x.success!==true)x=await env.ASK_JOURNAL.prepare("UPDATE ask_attempts SET stage=?,finished_at=?,receipt_hash=? WHERE request_id=? AND stage='accepted'").bind(stage,now,hash,id).run();''')
change('worker.mjs','purgeAttempts,boundedModel}', 'purgeAttempts,boundedModel,planFailureCode}')
change('worker.mjs',"let plan,status='planned';","let plan,status='planned',failureCode=null;")
change('worker.mjs',"catch{status='invalid_plan'}","catch(e){status='invalid_plan';failureCode=planFailureCode(e)}")
change('worker.mjs','finishAttempt(env,ctx,started,requestId,status,receipt);','finishAttempt(env,ctx,started,requestId,status,receipt,Date.now(),failureCode);')
migration=(src/'failure-code.sql').read_text()
with (dst/'schema.sql').open('a') as f:f.write('\n'+migration+'\n')
shutil.copy2(src/'failure-code.sql',dst/'failure-code.sql')
change('attempts-test.mjs',"eq(rows().at(-1).stage,'invalid_plan');","eq(rows().at(-1).stage,'invalid_plan');eq(rows().at(-1).failure_code,'json_syntax');")
# Preserve existing browser diagnostics and all example randomization.
change('client.mjs','Не вдалося розпізнати запит. Спробуйте переформулювати його.','Уточніть місто, показник (кількість тривог або час під тривогою) та, за потреби, період.')
change('client.mjs','Could not interpret the question. Try rephrasing it.','Specify the city, metric (alert count or time under alert), and a period if needed.')
change('browser.mjs',"const plan=mode==='ordinal'?","const plan=mode==='weekday_all'?{op:'weekday_average',city:'kyiv',metric:'count'}:mode==='ordinal'?")
change('browser.mjs',"results.push({lang,viewport:tag,reports:15,votes:2,status:'PASS'});","""await ask(uk?'У який день тижня у Києві найбільше тривог?':'Which day of the week has the most alerts in Kyiv?','weekday_all');await expectReport(16,'answered');ok((await page.locator('#askInlineAnswer').innerText()).includes(uk?'За всю доступну історію':'Across the full available history'));ok((await page.locator('#askInlineAnswer').innerText()).includes(uk?'Найнижчий середній показник':'Lowest average'));
  results.push({lang,viewport:tag,reports:16,votes:2,status:'PASS'});""")
print("ASK_WEEKDAY_HISTORY_CANDIDATE_PREPARED",json.dumps({f:hashlib.sha256((dst/f).read_bytes()).hexdigest() for f in receipt["moduleSHA256"]}))
