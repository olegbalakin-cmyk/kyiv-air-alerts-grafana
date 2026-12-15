# Read-only permission check; never expose tokens or list private database contents.
import os,re,urllib.request,urllib.error,json
account=os.environ.get("CLOUDFLARE_ACCOUNT_ID","").strip()
token=os.environ.get("CLOUDFLARE_API_TOKEN","").strip()
assert token and re.fullmatch(r"[a-fA-F0-9]{32}",account)
req=urllib.request.Request("https://api.cloudflare.com/client/v4/accounts/"+account+"/d1/database?per_page=1",headers={"Authorization":"Bearer "+token})
try:
 with urllib.request.urlopen(req,timeout=20) as res:
  d=json.load(res);assert d.get("success") is True
  print("ASK_D1_READ_PERMISSION",res.status,"WRITE_NOT_PROVEN")
except urllib.error.HTTPError as e:
 print("ASK_D1_READ_PERMISSION",e.code,"WRITE_NOT_PROVEN")
 if e.code not in (401,403):raise
