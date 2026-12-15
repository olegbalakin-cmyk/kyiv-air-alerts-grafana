import os
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ops"))
import seo_monthly_publish as p

NOW = datetime(2026, 12, 8, 10, tzinfo=timezone.utc)

def ready():
    return dict(decision="READY", reason="ALL_23_NEW_MONTHS_VERIFIED",
        target_month="2026-11", generation="2026-12-08T08:17:12Z",
        verified_full_months=415, published_full_months=392,
        missing_target_cities=[], target_city_totals={str(i): {} for i in range(23)},
        revised_prior_months=[], build_pass=True, new_month_pages_verified=46,
        published_manifest_sha256="a"*64, published_source_git_blob="b"*40,
        candidate_git_blob="c"*40)

class PromotionTests(unittest.TestCase):
    def test_exact_new_month(self):
        self.assertEqual(p.promotion_gate(ready(), NOW), "AUTO_READY")
    def test_duplicate_no_deploy(self):
        r=ready(); r["decision"]="NO_CHANGE"; r["revised_prior_months"]=[["kyiv","2026-10"]]
        self.assertEqual(p.promotion_gate(r, NOW), "NO_CHANGE")
    def test_old_month_revision_blocks(self):
        r=ready(); r["revised_prior_months"]=[["kyiv","2026-10"]]
        self.assertEqual(p.promotion_gate(r, NOW), "BLOCKED:HISTORICAL_REVISION_REVIEW")
    def test_multiple_missing_months_block(self):
        r=ready(); r["published_full_months"]=369
        self.assertEqual(p.promotion_gate(r, NOW), "BLOCKED:NOT_EXACTLY_ONE_NEW_MONTH")
    def test_stale(self):
        r=ready(); r["generation"]="2026-12-01T10:00:00Z"
        self.assertEqual(p.promotion_gate(r, NOW), "BLOCKED:STALE_OR_FUTURE_SOURCE")
    def test_future(self):
        r=ready(); r["generation"]="2026-12-08T10:01:00Z"
        self.assertEqual(p.promotion_gate(r, NOW), "BLOCKED:STALE_OR_FUTURE_SOURCE")
    def test_missing_coverage(self):
        r=ready(); r["decision"]="BLOCKED"; r["reason"]="PREVIOUS_MONTH_NOT_VERIFIED_FOR_23"
        self.assertTrue(p.promotion_gate(r,NOW).startswith("BLOCKED"))
    def test_build_proof(self):
        for key,value in [("build_pass",False),("new_month_pages_verified",45),
                          ("published_manifest_sha256","missing"),("missing_target_cities",["kyiv"])]:
            r=ready(); r[key]=value
            self.assertEqual(p.promotion_gate(r,NOW),"BLOCKED:INCOMPLETE_PROOF")
    def test_window(self):
        self.assertEqual(p.promotion_gate(ready(),datetime(2026,12,11,tzinfo=timezone.utc)),
                         "BLOCKED:OUTSIDE_MONTH_WINDOW")
    def test_explicit_schedule_only(self):
        yes=("schedule","refs/heads/main","1","true","AUTO_READY")
        self.assertTrue(p.authorized(*yes))
        for idx,value in [(0,"push"),(0,"workflow_dispatch"),(1,"refs/heads/site-prod"),
                          (2,"2"),(3,"false"),(4,"NO_CHANGE"),(4,"BLOCKED")]:
            args=list(yes); args[idx]=value
            self.assertFalse(p.authorized(*args))
    def test_semantic_html(self):
        a=b'<html lang="uk"><body><p id="a" class="b">Hi</p></body></html>'
        b=b'<html lang="uk"><body>\n<p class="b" id="a">Hi</p>\n</body></html>'
        self.assertEqual(p.semantic(a),p.semantic(b))
        self.assertNotEqual(p.semantic(a),p.semantic(b.replace(b"Hi",b"Bye")))
    def test_known_rum_only(self):
        a=b'<html><body></body></html>'
        b=b'<html><body><script id="netlify-rum-container" src="/.netlify/scripts/rum"></script></body></html>'
        self.assertEqual(p.semantic(a),p.semantic(b))
        with self.assertRaises(ValueError):
            p.semantic(b.replace(b"/.netlify/scripts/rum",b"https://evil.invalid/x"))
    def test_ask_assets_are_preserved(self):
        for name in ("ask-inline.css", "ask-inline.mjs", "ask-inline-core.mjs",
                     "ask-inline-calendar.mjs", "ask-inline-config.json"):
            self.assertIn(name, p.PUBLISH_ASSETS)
        self.assertEqual(len(set(p.PUBLISH_ASSETS)), 21)
    def test_workflow_no_change_cannot_get_token(self):
        wf=(Path(__file__).resolve().parents[1]/".github/workflows/seo-monthly-archive-prepare.yml").read_text()
        self.assertIn("steps.prepare.outputs.decision == 'AUTO_READY'",wf)
        self.assertIn("github.event_name == 'schedule'",wf)
        self.assertIn("github.run_attempt == 1",wf)
        self.assertEqual(wf.count("secrets.NETLIFY_AUTH_TOKEN"),1)
        self.assertIn("group: netlify-production-site",wf)
        self.assertIn("cancel-in-progress: false",wf)

if __name__=="__main__":
    unittest.main()
