"""Read-only comparison of immutable deploy and production hostname; never redeploy."""
import difflib,hashlib,json,re,subprocess,sys
from pathlib import Path
site,out=map(Path,sys.argv[1:3])
out.mkdir(parents=True,exist_ok=True)
prod="https://ukraine-air-alerts.netlify.app/"
immutable="https://6b21033a428d5f71e0b06fb2--ukraine-air-alerts.netlify.app/"
def get(base,rel,query):
 p=out/"download.tmp";h=out/"headers.tmp"
 subprocess.run(["curl","-fsSL","--retry","2","--max-time","20","-D",str(h),base+rel+query,"-o",str(p)],check=True)
 return p.read_bytes(),{x.split(":",1)[0].lower():x.split(":",1)[1].strip() for x in h.read_text().splitlines() if ":" in x and x.split(":",1)[0].lower() in ("etag","age","cache-status","content-type","x-nf-request-id","last-modified")}
def sha(x):return hashlib.sha256(x).hexdigest()
def strip_rum(raw):
 def replace(m):
  attrs=m.group().split(b">",1)[0]
  if re.search(rb'\bid="netlify-rum-container"',attrs) and re.search(rb'\bsrc="/\.netlify/scripts/rum(?:\?[^"]*)?"',attrs):return b""
  return m.group()
 return re.sub(rb'<script\b[^>]*>\s*</script>',replace,raw)
def normalize(x):return re.sub(rb'>[ \t\r\n]+<',b'><',x).strip()
def html_match(expected,served):
 clean=strip_rum(served)
 if served==expected:return "EXACT"
 if clean!=served and normalize(clean)==normalize(expected):return "NETLIFY_RUM_ONLY"
 return "DIFF"
assets=("app.js","styles.css","ask-inline.mjs","ask-inline-core.mjs","ask-inline-calendar.mjs","ask-inline.css","ask-inline-config.json","kpi-range.js","historical-daily-kpi.json","weekday-distribution.js","weekday-ui.js","weekday-dayparts.json","active-23-provisional.js","active-23-chart-overlay.js","sitemap.xml","static-archive-manifest.json","stats/air-alerts-monthly.csv","stats/air-alerts-daily.csv","googlee4178c8bc4038601.html")
rows=[]
for rel,local in [*((x,x) for x in assets),("","index.html"),("en/","en/index.html")]:
 expected=(site/local).read_bytes();ishtml=local.endswith("index.html")
 for label,base,query in [("immutable",immutable,""),("production",prod,""),("production-bust",prod,"?v=20261215-ask-production1")]:
  try:
   served,headers=get(base,rel,query)
   match=html_match(expected,served) if ishtml else "EXACT" if served==expected else "DIFF"
   row={"file":local,"origin":label,"result":match,"expected":sha(expected),"actual":sha(served),"headers":headers}
   if match=="DIFF":
    if local=="historical-daily-kpi.json":
     j=json.loads(served);row["generatedAt"]=j.get("meta",{}).get("generated_at");row["verifiedCities"]=j.get("meta",{}).get("verified_count")
    elif ishtml:
     diff=list(difflib.unified_diff(expected.decode().splitlines(),served.decode().splitlines(),fromfile="expected",tofile="served",n=1))
     (out/(label+"-"+("en" if rel else "uk")+".diff")).write_text("\n".join(diff)+"\n")
     row["askMarker"]=b'id="askInline"' in served
     print("ASK_HTML_DIFF",label,local,"\n".join(diff[:12])[:1800])
   rows.append(row)
   if match=="DIFF":print("ASK_READBACK_DIFF",json.dumps(row,ensure_ascii=False))
  except Exception as e:
   rows.append({"file":local,"origin":label,"result":"FETCH_ERROR","error":type(e).__name__})
(out/"comparison.json").write_text(json.dumps(rows,indent=2))
for label in ("immutable","production","production-bust"):
 rr=[x for x in rows if x["origin"]==label]
 print("ASK_READBACK_SUMMARY",label,len(rr),sum(x["result"] in ("EXACT","NETLIFY_RUM_ONLY") for x in rr))
