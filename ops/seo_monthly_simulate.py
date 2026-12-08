#!/usr/bin/env python3
"""Read-only integration fixture: pretend November has not yet been published."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
from unittest.mock import patch
import seo_monthly_archive as m
import seo_monthly_publish as p

source = Path(sys.argv[1]).resolve()
proof = Path(sys.argv[2]).resolve()
now = datetime(2026,12,8,10,tzinfo=timezone.utc)
p.verify_pins(source)
scripts=source/m.PREFIX/"scripts"
builder=m.load_module(scripts/"build_historical_static_archive.py","sim_builder")
exporter=m.load_module(scripts/"export_verified_neon_historical_kpi.py","sim_exporter")
dashboard=json.loads((source/m.PREFIX/"data/dashboard_data.json").read_bytes())
old=exporter.verified_index(dashboard)
for city in old["cities"].values():
    assert "2026-11" in city["verified_metric_months"]
    city["verified_metric_months"].remove("2026-11")
old["meta"]["verified_full_metric_months"]-=23
raw=(json.dumps(old,ensure_ascii=False,separators=(",",":"))+"\n").encode()
prior=builder.verified_series(old)
manifest=json.dumps({"source_git_blob":m.blob(raw),"cities":23}).encode()
with patch.object(m,"published_baseline",return_value=(manifest,raw,prior)):
    report=m.prepare(source,proof,now.astimezone(m.KYIV).date())
decision=p.promotion_gate(report,now)
assert decision=="AUTO_READY",report
p.verify_bundle(source,proof,report)
p.write_report(proof,report,decision)
assert report["new_month_pages_verified"]==46
assert report["verified_full_months"]-report["published_full_months"]==23
assert not p.authorized("push","refs/heads/main","1","true",decision)
print("SIMULATED_NEW_MONTH_BUILD_PASS",report["target_month"],"46 pages; NO DEPLOY")
