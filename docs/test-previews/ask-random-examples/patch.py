"""Patch only the two localized HTML entry points and the preview client."""
import hashlib,json,sys
from pathlib import Path
site,receipt,proof=map(Path,sys.argv[1:4]);src=Path(__file__).resolve().parent
root=site/"review-ask-2026-12-14"
version="20261215-examples1"
oldver="20261215-multilingual1"
for rel in ("index.html","en/index.html"):
 p=root/rel;s=p.read_text();old='src="ask-inline.mjs?v='+oldver+'"'
 assert s.count(old)==1,rel
 p.write_text(s.replace(old,'src="ask-inline.mjs?v='+version+'"'))
p=root/"ask-inline.mjs";s=p.read_text()
needle="root.querySelectorAll('.ask-example').forEach(el=>el.addEventListener('click',()=>{if(busy)return;input.value=el.textContent.trim();input.focus();status.textContent=''}));"
assert s.count(needle)==1
# Keep the two original HTML buttons as the no-JavaScript fallback; use
# textContent to fill their labels, without changing layout or event behavior.
code=(src/"examples.mjs").read_text().replace("export const EXAMPLES","const EXAMPLES").replace("export function pickTwo","function pickTwo")
s=s.replace(needle,code+"\nconst exampleButtons=[...root.querySelectorAll('.ask-example')];\nif(exampleButtons.length===2)pickTwo(EXAMPLES).forEach((example,i)=>{exampleButtons[i].textContent=example[lang];exampleButtons[i].dataset.exampleId=example.id});\n"+needle)
p.write_text(s)
before=json.loads(receipt.read_text())["files"];after={str(f.relative_to(site)):hashlib.sha256(f.read_bytes()).hexdigest() for f in site.rglob("*") if f.is_file()}
assert before.keys()==after.keys()
changed={f for f in before if before[f]!=after[f]}
assert changed=={"review-ask-2026-12-14/"+f for f in ("index.html","en/index.html","ask-inline.mjs")},changed
proof.mkdir(parents=True,exist_ok=True)
(proof/"changed-sha256.txt").write_text("".join(after[f]+"  "+f+"\n" for f in sorted(changed)))
(proof/"patch.json").write_text(json.dumps({"status":"PASS","changed":sorted(changed),"unchanged":len(before)-len(changed),"production":False},indent=2))
print("ASK_RANDOM_EXAMPLES_PATCH_PASS",len(changed),len(before)-len(changed))
