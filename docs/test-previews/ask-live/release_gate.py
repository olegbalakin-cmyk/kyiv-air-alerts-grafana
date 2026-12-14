"""Fail closed if any Ask Data UI string still describes disconnected AI or mock data."""
import json,re,sys
from pathlib import Path
BAD=("у тестовій версії працюють перевірені приклади","довільні запитання стануть доступні","довільні запитання будуть доступні","без підключення ші","після підключення ші","ші розпізнаватиме","verified examples work in this preview","this preview supports verified examples","free-text questions will be available","when ai is connected","ai not connected","test snapshot","тестовий знімок","ask-inline-fixture.json","manualpanel","dummy.token","local-test-token","mock-secret")
def check_release(site,production=False):
 site=Path(site)
 sources=[site/"index.html",site/"en/index.html",site/"app.js",site/"ask-inline.mjs"]
 for f in sources:
  s=f.read_text(encoding="utf-8").lower()
  for bad in BAD:assert bad not in s,(f.name,bad)
  if production:assert "тестова версія · дані станом" not in s and "preview · data as of" not in s,(f.name,"preview banner")
 assert not (site/"ask-inline-fixture.json").exists()
 cfg=json.loads((site/"ask-inline-config.json").read_text())
 assert cfg["mode"]=="live" and re.fullmatch(r"https://[a-z0-9.-]+\.workers\.dev/interpret",cfg["endpoint"])
 assert re.fullmatch(r"0x[A-Za-z0-9_-]{10,60}",cfg["siteKey"])
 if production:
  assert cfg["origin"]=="https://ukraine-air-alerts.netlify.app"
  assert cfg["dataUrl"]=="https://raw.githubusercontent.com/olegbalakin-cmyk/kyiv-air-alerts-grafana/site-prod/kyiv-air-alerts-grafana/data/dashboard_data.json"
  assert "ask-data-local-test" not in cfg["endpoint"] and "air-alerts-ask-data-preview" not in cfg["endpoint"]
  assert cfg["siteKey"]!="0xLOCALMOCKTESTKEY123456789"
 print("ASK_RELEASE_COPY_GATE_PASS", "production" if production else "live-preview-copy")
if __name__=="__main__":check_release(sys.argv[1],"--production" in sys.argv[2:])
