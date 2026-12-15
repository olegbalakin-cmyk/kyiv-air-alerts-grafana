"""Verify the corrective bundle against the last accepted 415-month archive."""
import hashlib,importlib.util,json,re,sys,urllib.request
from pathlib import Path
from xml.etree import ElementTree as ET
root=Path("_site");data=Path("kyiv-air-alerts-grafana/data/dashboard_data.json")
scripts=Path("kyiv-air-alerts-grafana/scripts")
def load(file):
 spec=importlib.util.spec_from_file_location(file,scripts/(file+".py"))
 m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
builder=load("build_historical_static_archive");exporter=load("export_verified_neon_historical_kpi")
dashboard=json.loads(data.read_bytes());raw=(root/"historical-daily-kpi.json").read_bytes();index=json.loads(raw)
assert index==exporter.verified_index(dashboard),"STALE_OR_DIFFERENT_ARCHIVE_SOURCE"
assert (root/"data.json").read_bytes()==data.read_bytes()
previous="https://6b17c12162032dc4df20ecc1--ukraine-air-alerts.netlify.app/historical-daily-kpi.json"
req=urllib.request.Request(previous,headers={"Cache-Control":"no-cache","User-Agent":"AirAlertsCorrectiveQA/1.0"})
with urllib.request.urlopen(req,timeout=40) as f: prior=f.read(25000000)
assert hashlib.sha256(prior).hexdigest()=="81afa941f2c6fe154ca7add32118a8cba9ae7e6ccadd554743412a1fc33be56e","PRIOR_ARCHIVE_WITNESS_DRIFT"
old=builder.verified_series(json.loads(prior));new=builder.verified_series(index)
assert len(old)==len(new)==23 and set(old)==set(new)
old_months={(c,m["ym"]) for c,s in old.items() for m in s["months"]}
new_months={(c,m["ym"]) for c,s in new.items() for m in s["months"]}
assert len(old_months)==415 and old_months<=new_months
manifest=json.loads((root/"static-archive-manifest.json").read_bytes())
assert manifest["cities"]==23 and manifest["verified_full_months"]==len(new_months)
assert manifest["source_sha256"]==hashlib.sha256(raw).hexdigest()
assert manifest["month_pages_both_languages"]==2*len(new_months)
sitemap={e.text for e in ET.parse(root/"sitemap.xml").getroot().findall("{http://www.sitemaps.org/schemas/sitemap/0.9}url/{http://www.sitemaps.org/schemas/sitemap/0.9}loc")}
assert len(sitemap)==manifest["sitemap_url_count"] and len(sitemap)>=982
checked=[]
for c,s in new.items():
 assert s["type"]==old[c]["type"]
 m=next(x for x in s["months"] if x["ym"]=="2026-11")
 d=next(x for x in dashboard["cities"][c]["monthly"] if x["month"]=="2026-11")
 assert d.get("is_partial_period") is not True
 assert m["count"]==d["alerts_started"] and abs(m["seconds"]-d["total_alert_duration_seconds"])<=0.01,(c,m["ym"])
 for lang in ("uk","en"):
  route=builder.routes(lang,c,"2026-11");p=root/route.strip("/")/"index.html";html=p.read_text()
  assert 'lang="'+lang+'"' in html
  assert re.search(r'data-month-count="'+str(m["count"])+r'"',html)
  sec=re.search(r'data-month-seconds="([0-9.]+)"',html);assert sec and abs(float(sec[1])-m["seconds"])<=0.01
  assert builder.SITE+route in sitemap
  checked.append({"city":c,"language":lang,"month":"2026-11"})
for c,ym in new_months:
 for lang in ("uk","en"):
  route=builder.routes(lang,c,ym)
  assert (root/route.strip("/")/"index.html").is_file() and builder.SITE+route in sitemap
assert all((root/"stats"/f).is_file() and (root/"stats"/f).stat().st_size>100 for f in ("air-alerts-monthly.csv","air-alerts-daily.csv"))
report={"status":"PASS","cities":23,"priorMonths":len(old_months),"candidateMonths":len(new_months),"sitemapUrls":len(sitemap),"novemberPages":len(checked),"sourceSHA256":manifest["source_sha256"],"generation":index["meta"]["generated_at"],"novemberChecks":checked}
Path(sys.argv[1]).write_text(json.dumps(report,indent=2))
print("CORRECTIVE_ARCHIVE_PASS",json.dumps({k:v for k,v in report.items() if k!="novemberChecks"}))
