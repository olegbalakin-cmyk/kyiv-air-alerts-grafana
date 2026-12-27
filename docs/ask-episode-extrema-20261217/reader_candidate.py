"""Integrate the additive calculation into a detached, exact accepted C6 generator copy.
No runtime DB, collector, branch, or release modification. Later release integration
requires independent owner approval and revalidation against the then-current pin.
"""
from pathlib import Path
import shutil,sys,subprocess
source,helper,out=map(Path,sys.argv[1:4])
assert not out.exists()
# Check the exact accepted reader blob before adding only one import and call.
assert subprocess.check_output(['git','hash-object',str(source)],text=True).strip()=='34d8fa1dc0b25d0a88de2d6dcc73061cfe0771da'
s=source.read_text();anchor="    candidate=out/'candidate'\n"
assert s.count(anchor)==1
s=s.replace(anchor,"    from scripts.episode_records import augment_episode_records\n    augment_episode_records(payload['historical_daily_kpi'], derived, {key: [(a.start, a.end) for a in alerts[key]] for key in keys})\n"+anchor)
compile(s,str(source),'exec');out.mkdir(parents=True)
(out/'neon_json_shadow_generator.py').write_text(s);shutil.copyfile(helper,out/'episode_records.py')
print('DETACHED_CANONICAL_GENERATOR_INTEGRATION_PASS')
