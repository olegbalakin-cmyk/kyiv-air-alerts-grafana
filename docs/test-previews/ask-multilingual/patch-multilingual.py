import hashlib,json,sys
from pathlib import Path
site,receipt,src,out=map(Path,sys.argv[1:5]);root=site/"review-ask-2026-12-14"
version="20261215-multilingual1"
for rel,uk in (("index.html",True),("en/index.html",False)):
 p=root/rel;h=p.read_text();old='src="ask-inline.mjs?v=20261215-diagnostics1"';assert h.count(old)==1,rel
 h=h.replace(old,'src="ask-inline.mjs?v='+version+'"')
 notice="ШІ розпізнає запит, показники розраховуються за даними сайту." if uk else "AI interprets questions; figures are calculated from site data."
 new="Запитання можна ставити різними мовами; відповідь — мовою сайту. " if uk else "You can ask questions in different languages; answers use the site language. "
 assert h.count(notice)==1,rel
 p.write_text(h.replace(notice,new+notice))
client=(src/"client.mjs").read_text().replace("from './ask-inline-core.mjs'","from './ask-inline-core.mjs?v="+version+"'").replace("from './ask-inline-calendar.mjs'","from './ask-inline-calendar.mjs?v="+version+"'")
(root/"ask-inline.mjs").write_text(client)
(root/"ask-inline-core.mjs").write_bytes((src/"core.mjs").read_bytes())
calendar=(src/"calendar.mjs").read_text().replace("from './core.mjs'","from './ask-inline-core.mjs?v="+version+"'")
(root/"ask-inline-calendar.mjs").write_text(calendar)
old=json.loads(receipt.read_text())["files"];new={str(p.relative_to(site)):hashlib.sha256(p.read_bytes()).hexdigest() for p in site.rglob("*") if p.is_file()}
assert old.keys()==new.keys();changed={f for f in old if old[f]!=new[f]}
assert changed=={"review-ask-2026-12-14/"+f for f in ("index.html","en/index.html","ask-inline.mjs","ask-inline-core.mjs","ask-inline-calendar.mjs")},changed
out.mkdir(parents=True,exist_ok=True)
(out/"changed-sha256.txt").write_text("".join(new[f]+"  "+f+"\n" for f in sorted(changed)))
(out/"receipt.json").write_text(json.dumps({"status":"PASS","changed":sorted(changed),"unchanged":len(old)-len(changed),"production":False},indent=2))
print("ASK_MULTILINGUAL_PATCH_PASS",len(changed),len(old)-len(changed))
