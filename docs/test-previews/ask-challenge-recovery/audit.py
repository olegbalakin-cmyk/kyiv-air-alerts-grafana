# Read-only aggregate of exact owner-reported test query; no stored text or receipt exported.
import os,json,urllib.request,re
a=os.environ["CLOUDFLARE_ACCOUNT_ID"].strip();t=os.environ["CLOUDFLARE_API_TOKEN"].strip()
assert re.fullmatch(r"[a-fA-F0-9]{32}",a) and t
base="https://api.cloudflare.com/client/v4/accounts/"+a
def req(path,body=None):
 r=urllib.request.Request(base+path,data=None if body is None else json.dumps(body).encode(),headers={"Authorization":"Bearer "+t,"Content-Type":"application/json"})
 with urllib.request.urlopen(r,timeout=20) as res:
  d=json.load(res);assert d["success"];return d["result"]
dbs=req("/d1/database?per_page=100"); matches=[x for x in dbs if x["name"]=="air-alerts-ask-journal-test"];assert len(matches)==1
d=req("/d1/database/"+matches[0]["uuid"]+"/query",{"sql":"SELECT interpretation_status, report_status, COUNT(*) AS n FROM ask_journal WHERE lower(trim(question))=lower(?) AND created_at >= (unixepoch('now')-3600)*1000 GROUP BY interpretation_status,report_status","params":["Коли був передостанній день в Києві без тривог?"]})
print("ASK_OWNER_QUERY_AGGREGATE",json.dumps(d[0]["results"]))
