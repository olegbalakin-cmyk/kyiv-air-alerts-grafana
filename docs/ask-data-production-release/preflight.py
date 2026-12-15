import json,os,sys,urllib.request
from pathlib import Path
token=os.environ.get("NETLIFY_AUTH_TOKEN","").strip();assert token
site="b5aafc46-7468-4070-baf1-db80a4d30501"
def api(p):
 with urllib.request.urlopen(urllib.request.Request("https://api.netlify.com/api/v1"+p,headers={"Authorization":"Bearer "+token,"Accept":"application/json"}),timeout=30) as f:return json.load(f)
s=api("/sites/"+site);d=(s.get("published_deploy") or {});assert s["id"]==site and s["name"]=="ukraine-air-alerts"
assert d["id"]=="6b17c12162032dc4df20ecc1","Production deploy changed; stop"
x=api("/deploys/"+d["id"]);assert x["locked"] is True and x["state"]=="ready" and x["site_id"]==site
Path(sys.argv[1]).write_text(json.dumps({"id":d["id"],"locked":True,"ready":True,"site":site}))
print("NETLIFY_PREVIOUS_PRODUCTION_LOCK_PASS",d["id"])
