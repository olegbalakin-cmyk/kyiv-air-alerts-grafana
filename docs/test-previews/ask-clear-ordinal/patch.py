import hashlib,json,sys
from pathlib import Path
site,receipt,src,out=map(Path,sys.argv[1:5]);root=site/"review-ask-2026-12-14"
for rel in ("index.html","en/index.html"):
 p=root/rel;h=p.read_text();old='src="ask-inline.mjs?v=20261215-single-check1"';assert h.count(old)==1,rel
 p.write_text(h.replace(old,'src="ask-inline.mjs?v=20261215-clear-ordinal1"'))
(root/"ask-inline.mjs").write_bytes((src/"client.mjs").read_bytes())
(root/"ask-inline-core.mjs").write_bytes((src/"core.mjs").read_bytes())
old=json.loads(receipt.read_text())["files"];new={str(p.relative_to(site)):hashlib.sha256(p.read_bytes()).hexdigest() for p in site.rglob("*") if p.is_file()}
assert old.keys()==new.keys();changed={f for f in old if old[f]!=new[f]}
assert changed=={"review-ask-2026-12-14/"+f for f in ("index.html","en/index.html","ask-inline.mjs","ask-inline-core.mjs")},changed
out.mkdir(parents=True,exist_ok=True)
(out/"changed-sha256.txt").write_text("".join(new[f]+"  "+f+"\n" for f in sorted(changed)))
(out/"receipt.json").write_text(json.dumps({"status":"PASS","changed":sorted(changed),"unchanged":len(old)-len(changed),"production":False},indent=2))
print("ASK_CLEAR_ORDINAL_PATCH_PASS",len(changed),len(old)-len(changed))
