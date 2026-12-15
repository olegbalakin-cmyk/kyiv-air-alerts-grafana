import hashlib,json,shutil,sys
from pathlib import Path
site,receipt,assets,longest,config,proof=map(Path,sys.argv[1:7])
target=site/"review-ask-2026-12-14"
cfg=json.loads(config.read_text())
assert cfg["endpoint"]=="https://air-alerts-ask-journal-preview.fototransistor.workers.dev/interpret"
assert cfg["origin"]=="https://olegbalakin-cmyk.github.io"
assert cfg["dataUrl"]=="data.json"
def once(s,a,b):
 assert s.count(a)==1,a[:100]
 return s.replace(a,b,1)
for f,uk in [(target/"index.html",True),(target/"en/index.html",False)]:
 h=f.read_text()
 old="ШІ розпізнає запит, показники розраховуються за даними сайту. Не вводьте персональні дані." if uk else "AI interprets your question; figures are calculated from site data. Do not enter personal information."
 new="ШІ розпізнає запит, показники розраховуються за даними сайту. Запитання та відповіді зберігаємо 90 днів для покращення сервісу (щоденне очищення). Не вводьте персональні дані." if uk else "AI interprets questions; figures are calculated from site data. We retain questions and answers for 90 days to improve the service (daily cleanup). Do not enter personal information."
 h=once(h,old,new)
 h=once(h,'src="ask-inline.mjs?v=20261215-month-fix1"','src="ask-inline.mjs?v=20261215-journal1"')
 h=once(h,'href="ask-inline.css?v=20261215-live1"','href="ask-inline.css?v=20261215-journal1"')
 f.write_text(h)
shutil.copyfile(assets/"client.mjs",target/"ask-inline.mjs")
shutil.copyfile(longest/"core.mjs",target/"ask-inline-core.mjs")
(target/"ask-inline-calendar.mjs").write_text((longest/"calendar.mjs").read_text().replace("from './core.mjs'","from './ask-inline-core.mjs'"))
# Calendar is unchanged relative to the accepted current-month preview.
css=target/"ask-inline.css";css.write_text(css.read_text()+"\n"+(assets/"feedback.css").read_text())
(target/"ask-inline-config.json").write_text(json.dumps(cfg)+"\n")
assert (target/"site_derived.json").is_file()
old=json.loads(receipt.read_text())["files"]
new={str(p.relative_to(site)):hashlib.sha256(p.read_bytes()).hexdigest() for p in site.rglob("*") if p.is_file()}
assert old.keys()==new.keys()
changed={f for f in old if old[f]!=new[f]}
prefix="review-ask-2026-12-14/"
expected={prefix+f for f in ("index.html","en/index.html","ask-inline.mjs","ask-inline-core.mjs","ask-inline.css","ask-inline-config.json")}
assert changed==expected,changed
proof.mkdir(parents=True,exist_ok=True)
(proof/"changed-sha256.txt").write_text("".join(new[f]+"  "+f+"\n" for f in sorted(changed)))
(proof/"page-patch.json").write_text(json.dumps({"changed":sorted(changed),"unchanged":len(old)-len(changed),"production":False},indent=2))
print("ASK_JOURNAL_PREVIEW_PATCH_PASS",len(changed),"changed",len(old)-len(changed),"unchanged")
