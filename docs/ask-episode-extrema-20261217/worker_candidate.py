"""Patch a verified historical Worker proof copy only. Never call deployment APIs."""
from pathlib import Path
import re,sys,shutil

bundle,candidate,dest = map(Path,sys.argv[1:4])
assert not dest.exists()
shutil.copytree(bundle,dest)
core=dest/"core.mjs"
assert core.read_bytes()==(candidate/"baseline-core.mjs").read_bytes()
core.write_bytes((candidate/"ask-inline-core.mjs").read_bytes())
calendar=dest/"calendar.mjs"
s=calendar.read_text()
helper=(candidate/"episode-intent.txt").read_text()
anchor="export function guardClarification(p,question,asOf){"
assert s.count(anchor)==1
s=s.replace(anchor, helper+"\n"+anchor+"\n const episode=episodeExtremumPlan(question,asOf);if(episode)return validatePlan(episode);")
calendar.write_text(s)
worker=dest/"worker.mjs"
s=worker.read_text()
assert "import {episodeExtremumPlan}" not in s
s="import {episodeExtremumPlan} from './calendar.mjs';\n"+s
anchor="const preset=presets.get(b.question.trim());"
assert s.count(anchor)==1
s=s.replace(anchor,"const episodePreset=episodeExtremumPlan(b.question,kyivDate(Date.now()));\n  const preset=presets.get(b.question.trim())??episodePreset;")
anchor='model:preset?"builtin-example-v1":MODEL'
assert s.count(anchor)==1
s=s.replace(anchor,'model:preset?(episodePreset?"builtin-episode-extremum-v1":"builtin-example-v1"):MODEL')
worker.write_text(s)
print("TEST_ONLY_WORKER_CANDIDATE",dest)
