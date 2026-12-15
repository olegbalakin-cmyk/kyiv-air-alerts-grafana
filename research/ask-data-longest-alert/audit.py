"""Read-only compact audit of already published aggregate episode maxima."""
import json,sys,hashlib,datetime,calendar
from pathlib import Path
src,out=map(Path,sys.argv[1:3])
d=json.loads((src/"dashboard_data.json").read_text())
s=json.loads((src/"site_derived.json").read_text())
idx=d["historical_daily_kpi"]
a=d["meta"]["publication_authority"]
assert a==s["meta"]["publication_authority"],"DERIVED_RELEASE_MISMATCH"
assert a["publication_allowed"] is True and a["scope"]=="PRODUCTION_NEON_GIT_RELEASE" and a["release_manifest_sha256"]==idx["meta"]["release_manifest_sha256"]
cities=s["explorations"]["cities"]
assert set(cities)==set(idx["cities"]) and len(cities)==23
report=[]
for k,c in cities.items():
 i=idx["cities"][k];start=datetime.date.fromisoformat(i["start"]);end=datetime.date.fromisoformat(i["end"])
 ds=datetime.date.fromisoformat(c["coverage_start"]);de=datetime.date.fromisoformat(c["analysis_end"])
 groups={}
 for n,count in enumerate(i["counts"]):
  day=start+datetime.timedelta(days=n);m=day.strftime("%Y-%m")
  g=groups.setdefault(m,{"days":0,"starts":0,"seconds":0})
  g["days"]+=1;g["starts"]+=count;g["seconds"]+=i["daily_total_alert_duration_seconds"][n]
 monthly=c["monthly"]; rows={x["month"]:x for x in monthly}
 valid=[];issues=[]
 if ds!=start or de!=end:issues.append("coverage_mismatch")
 if c["source_type"]!=i["source_type"]:issues.append("source_type_mismatch")
 if set(rows)!=set(groups) or len(rows)!=len(monthly):issues.append("month_inventory")
 for m,g in groups.items():
  x=rows.get(m)
  if not x:continue
  if x["days_covered"]!=g["days"] or x["alerts_started"]!=g["starts"]:
   issues.append({"month":m,"problem":"days_or_starts","expected":[g["days"],g["starts"]],"derived":[x["days_covered"],x["alerts_started"]]})
  v=x.get("longest_alert_min")
  if g["starts"]==0 and v is not None:issues.append({"month":m,"problem":"zero_start_nonnull_max"})
  if g["starts"]>0 and (not isinstance(v,(float,int)) or isinstance(v,bool) or v<=0):issues.append({"month":m,"problem":"missing_episode_max"})
  if x.get("max_duration_min")!=v:issues.append({"month":m,"problem":"duplicate_max_mismatch"})
  if isinstance(v,(int,float)) and not isinstance(v,bool) and v>0:valid.append((v,m))
  if abs(x["alert_hours"]*3600-g["seconds"])>2.0:issues.append({"month":m,"problem":"duration_parity","seconds_diff":round(x["alert_hours"]*3600-g["seconds"],2)})
 maxv=max((v for v,m in valid),default=None)
 report.append({"city":k,"coverage":[i["start"],i["end"]],"derived_coverage":[c["coverage_start"],c["analysis_end"]],"months":len(rows),"starts":sum(i["counts"]),"max_min":maxv,"months_of_max":[m for v,m in valid if v==maxv],"issues":issues})
result={"status":"AUDIT","release":a["release_manifest_sha256"],"generation":idx["meta"]["generated_at"],"derived_generation":s["meta"]["generated_at"],"duration_notes":s["explorations"]["meta"]["notes"]["duration_distribution"],"cities":report}
out.mkdir(parents=True,exist_ok=True)
(out/"longest-alert-source-audit.json").write_text(json.dumps(result,ensure_ascii=False,indent=2))
for x in report:
 print("ASK_LONGEST_SOURCE",json.dumps({**x,"issues":x["issues"][:4],"issue_count":len(x["issues"])},ensure_ascii=False))
print("ASK_LONGEST_AUDIT_END",sum(not x["issues"] for x in report),"of",len(report),"fully reconciled")
