"""Create a test-only source candidate. No data fetching, writing or publication."""
from pathlib import Path
import sys
import subprocess

source, dest = map(Path, sys.argv[1:3])
expected = "ad6c913ab7554eb59597702ee26a4b903b3d2c6f"
assert subprocess.check_output(["git", "hash-object", str(source)], text=True).strip() == expected
assert not dest.exists()
s = source.read_text(encoding="utf-8")
anchor = '            avg_duration = sum(durations) / len(durations) if durations else None'
assert s.count(anchor) == 1
s = s.replace(anchor, anchor + '\n            positive_completed = [v for v in durations if math.isfinite(v) and v > 0]')
anchor = '                "longest_alert_min": round(max(durations), 3) if durations else None,'
assert s.count(anchor) == 1
s = s.replace(anchor, anchor + '\n                "shortest_alert_seconds": min(positive_completed) * 60 if positive_completed else None,\n                "completed_positive_alerts": len(positive_completed),')
compile(s, str(dest), "exec")
dest.parent.mkdir(parents=True, exist_ok=True)
dest.write_text(s, encoding="utf-8")
print("TEST_ONLY_PRODUCER_CANDIDATE", dest)
