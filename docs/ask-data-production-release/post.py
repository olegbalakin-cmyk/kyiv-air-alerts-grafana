import hashlib,json,re,subprocess,sys
from pathlib import Path
site=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
base="https://ukraine-air-alerts.netlify.app/"
def get(rel):
 p=out/"download.tmp"
 subprocess.run(["curl","-fsSL","--retry","5","--retry-delay","2","--max-time","30",base+rel+"?v=20261215-ask-production1","-o",str(p)],check=True)
 return p.read_bytes()
for rel in ("app.js","styles.css","ask-inline.mjs","ask-inline-core.mjs","ask-inline-calendar.mjs","ask-inline-css-do-not-use"):
 if rel=="ask-inline-css-do-not-use":continue
 assert get(rel)==(site/rel).read_bytes(),rel
for rel in ("ask-inline.css","ask-inline-config.json","kpi-range.js","historical-daily-kpi.json","weekday-distribution.js","weekday-ui.js","weekday-dayparts.json","active-23-provisional.js","active-23-chart-overlay.js","sitemap.xml","static-archive-manifest.json","stats/air-alerts-monthly.csv","stats/air-alerts-daily.csv","googlee4178c8bc4038601.html"):
 assert get(rel)==(site/rel).read_bytes(),rel
for rel,local in (("","index.html"),("en/","en/index.html")):
 served=get(rel);expected=(site/local).read_bytes()
 if served!=expected:
  a,b=expected.rsplit(b"</body>",1);tail=b"</body>"+b
  assert served.startswith(a) and served.endswith(tail),local
  assert re.fullmatch(rb'\s*<script async id="netlify-rum-container" src="/\.netlify/scripts/rum"[^>]*></script>\s*',served[len(a):-len(tail)]),local
 assert b'id="askInline"' in served and b'id="askInlineChallenge"' in served
 (out/("uk.html" if not rel else "en.html")).write_bytes(served)
idx=json.loads((site/"historical-daily-kpi.json").read_text());assert idx["meta"]["verified_count"]==23
(out/"http-proof.json").write_text(json.dumps({"status":"PASS","cities":23,"assetParity":True,"bilingualHtml":True,"production":True},indent=2))
print("ASK_PRODUCTION_HTTP_AND_ASSETS_PASS")
