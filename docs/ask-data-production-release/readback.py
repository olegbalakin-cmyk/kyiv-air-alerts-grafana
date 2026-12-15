"""Read-only live byte comparison. Strip only independently identified Netlify RUM tag."""
import difflib,hashlib,json,re,subprocess,sys
from pathlib import Path
site,out=map(Path,sys.argv[1:3]);out.mkdir(parents=True,exist_ok=True)
base="https://ukraine-air-alerts.netlify.app/"
def get(rel):
 p=out/"download.tmp"
 subprocess.run(["curl","-fsSL","--retry","4","--max-time","30",base+rel+"?v=20261215-ask-readback2","-o",str(p)],check=True)
 return p.read_bytes()
assets=("app.js","styles.css","ask-inline.mjs","ask-inline-core.mjs","ask-inline-calendar.mjs","ask-inline.css","ask-inline-config.json","kpi-range.js","historical-daily-kpi.json","weekday-distribution.js","weekday-ui.js","weekday-dayparts.json","active-23-provisional.js","active-23-chart-overlay.js","sitemap.xml","static-archive-manifest.json","stats/air-alerts-monthly.csv","stats/air-alerts-daily.csv","googlee4178c8bc4038601.html")
for f in assets:assert get(f)==(site/f).read_bytes(),f
reports=[]
for rel,local in (("","index.html"),("en/","en/index.html")):
 served=get(rel);expected=(site/local).read_bytes()
 # Only remove the single Netlify-injected monitoring tag, in either head/body.
 # Attribute order may differ; require exact id and same-origin monitoring src.
 def strip_rum(raw):
  def replace(m):
   tag=m.group()
   attrs=tag.split(b">",1)[0]
   if re.search(rb'\bid="netlify-rum-container"',attrs) and re.search(rb'\bsrc="/\.netlify/scripts/rum(?:\?[^"]*)?"',attrs):
    return b""
   return tag
  return re.sub(rb'<script\b[^>]*>\s*</script>',replace,raw)
 clean=strip_rum(served)
 # Do not silently normalize arbitrary markup changes. Accept only exact
 # bytes or whitespace adjacent to tags after the known injection is removed.
 def normalize(x):
  return re.sub(rb'>[ \t\r\n]+<',b'><',x).strip()
 exact=served==expected
 netlify_only=(clean!=served and normalize(clean)==normalize(expected))
 if not (exact or netlify_only):
  diff=list(difflib.unified_diff(expected.decode().splitlines(),served.decode().splitlines(),fromfile="expected",tofile="served",n=1))
  (out/("uk.diff" if not rel else "en.diff")).write_text("\n".join(diff)+"\n")
  print("ASK_HTML_DIFF",local,"\n".join(diff[:18])[:3500])
 else:print("ASK_LIVE_HTML_PARITY_PASS",local,"exact" if exact else "Netlify RUM only")
 (out/("uk.html" if not rel else "en.html")).write_bytes(served)
 reports.append({"locale":"uk" if not rel else "en","exact":exact,"netlifyRumOnly":netlify_only,"pass":exact or netlify_only})
(out/"http-proof.json").write_text(json.dumps({"assets":len(assets),"html":reports,"status":"PASS" if all(x["pass"] for x in reports) else "DIFF_REVIEW"},indent=2))
print("ASK_PRODUCTION_ASSET_PARITY_PASS",len(assets))
