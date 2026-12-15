"""Assemble the diagnostic candidate from the verified ordinal and challenge previews."""
from pathlib import Path
import shutil,sys
root=Path(__file__).resolve().parent
target=Path(sys.argv[1])
shutil.copytree(root.parent/'ask-clear-ordinal',target)
def change(file,old,new):
 p=target/file
 s=p.read_text()
 assert s.count(old)==1,(file,old[:100],s.count(old))
 p.write_text(s.replace(old,new))
for name in ['browser.mjs','real-library.mjs','patch.py','preserve.py']:
 shutil.copy2(root.parent/'ask-challenge-recovery'/name,target/name)
for name in ['attempts.sql','attempts.mjs','attempts-test.mjs','worker.mjs','client.mjs']:
 shutil.copy2(root/name,target/name)
with (target/'schema.sql').open('a') as f:f.write('\n'+(target/'attempts.sql').read_text())
change('preserve.py','16877211365','16876627606')
change('patch.py','20261215-clear-ordinal1','20261215-challenge-recovery1')
change('patch.py','20261215-challenge-recovery1'))','20261215-diagnostics1'))')
change('patch.py','ASK_CHALLENGE_RECOVERY_PATCH_PASS','ASK_DIAGNOSTICS_PATCH_PASS')
change('browser.mjs',"eq(Object.keys(b).sort(),['notice','question','token']);","eq(Object.keys(b).sort(),['notice','question','requestId','token']);ok(/^[a-f0-9]{32}$/.test(b.requestId));")
change('browser.mjs',"if(mode==='service_error')return send(503,{error:'unavailable_or_invalid_plan',receipt});","""if(mode==='service_error')return send(503,{error:'model_error',receipt,requestId:b.requestId});
    if(mode==='model_timeout')return send(504,{error:'model_timeout',receipt,requestId:b.requestId});
    if(mode==='network')return r.abort('failed');
    if(mode==='invalid_plan')return send(503,{error:'invalid_plan',receipt,requestId:b.requestId});""")
change('browser.mjs',"return send(200,{plan,asOf:'2026-12-15',receipt})","return send(200,{plan,asOf:'2026-12-15',receipt,requestId:b.requestId})")
change('browser.mjs',"await expectReport(5,'service_error',false);eq(await fb.isVisible(),false);","await expectReport(5,'service_error',false);eq(await fb.isVisible(),false);ok((await page.locator('#askInlineStatus').innerText()).includes('(model_error)'));")
change('browser.mjs',"results.push({lang,viewport:tag,reports:9,votes:2,status:'PASS'});","""await ask(question,'model_timeout',false);await expectReport(10,'service_error',false);ok(/(?:Код:|Ref:) [a-f0-9]{32} \\(model_timeout\\)/.test(await page.locator('#askInlineStatus').innerText()));
  await ask(question,'invalid_plan',false);await expectReport(11,'service_error',false);ok((await page.locator('#askInlineStatus').innerText()).includes('(invalid_plan)'));
  await ask(question,'network',false);ok(/(?:Код:|Ref:) [a-f0-9]{32} \\(network\\)/.test(await page.locator('#askInlineStatus').innerText()));eq(reportCalls.length,initialReports+11);
  await ask(uk?'Коли був передостанній день в Києві без тривог?':'When was the second-to-last alert-free day in Kyiv?','ordinal');await expectReport(12,'answered');ok((await page.locator('#askInlineAnswer').innerText()).includes(date(expected.days[1])));
  results.push({lang,viewport:tag,reports:12,votes:2,status:'PASS'});""")
# Exact owner wording, one actual model call rather than repeating the previous suite.
p=target/'model-test.mjs';s=p.read_text()
start=s.index('const cases=[');end=s.index('];',start)+2
s=s[:start]+"""const cases=[['Коли був передостанній день в Києві без тривог?',{op:'last_clear_day',city:'kyiv',ordinal:2}]];"""+s[end:]
p.write_text(s)
# Verify existing isolated database and Worker bindings before additive migration.
p=target/'update-worker.py';s=p.read_text()
needle='assert bindings["ASK_JOURNAL"].get("database_id",bindings["ASK_JOURNAL"].get("id"))==db'
assert s.count(needle)==1
s=s.replace(needle,needle+"""
def d1(sql,params=None):
    rows,_=api("POST","/d1/database/"+db+"/query",{"sql":sql,"params":params or []},label="Isolated test D1")
    assert len(rows)==1 and rows[0].get("success") is True
    return rows[0].get("results",[])
for statement in (src/"attempts.sql").read_text().split(";"):
    if statement.strip():d1(statement.strip())
cols=d1("PRAGMA table_info(ask_attempts)")
assert [c["name"] for c in cols]==["request_id","created_at","finished_at","question","redacted","stage","receipt_hash"]
# Native schema and write/read/update/delete witness; only the random synthetic test row is removed.
probe=uuid.uuid4().hex;now=int(time.time()*1000)
assert not d1("SELECT request_id FROM ask_attempts WHERE request_id=?",[probe])
try:
    d1("INSERT INTO ask_attempts(request_id,created_at,question,redacted,stage) VALUES(?,?,?,?,?)",[probe,now,"synthetic diagnostic proof",0,"accepted"])
    assert d1("SELECT stage FROM ask_attempts WHERE request_id=?",[probe])==[{"stage":"accepted"}]
    d1("UPDATE ask_attempts SET stage=?,finished_at=? WHERE request_id=?",["model_timeout",now,probe])
    assert d1("SELECT stage FROM ask_attempts WHERE request_id=?",[probe])==[{"stage":"model_timeout"}]
finally:
    d1("DELETE FROM ask_attempts WHERE request_id=?",[probe])
assert not d1("SELECT request_id FROM ask_attempts WHERE request_id=?",[probe])
print("ASK_ATTEMPTS_NATIVE_D1_PASS")
""")
assert s.count('("worker.mjs","core.mjs","interpreter.mjs","calendar.mjs","journal.mjs")')==1
s=s.replace('("worker.mjs","core.mjs","interpreter.mjs","calendar.mjs","journal.mjs")','("worker.mjs","core.mjs","interpreter.mjs","calendar.mjs","journal.mjs","attempts.mjs")')
s=s.replace('("worker.mjs","core.mjs","calendar.mjs","interpreter.mjs")','("worker.mjs","core.mjs","calendar.mjs","interpreter.mjs","attempts.mjs","journal.mjs")')
p.write_text(s)
print("ASK_DIAGNOSTICS_CANDIDATE_PREPARED")
