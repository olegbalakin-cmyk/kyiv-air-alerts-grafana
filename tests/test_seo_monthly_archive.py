import importlib.util
from datetime import date
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("monthly", Path(__file__).resolve().parents[1] / "ops/seo_monthly_archive.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def series(months):
    return {str(i): {"type": "exact_city", "months": [{"ym": ym} for ym in months]}
            for i in range(23)}


class MonthlyArchiveTests(unittest.TestCase):
    def setUp(self):
        self.old = series(["2026-10"])
        self.new = series(["2026-10", "2026-11"])

    def test_calendar(self):
        self.assertEqual(m.month_before(date(2026, 12, 4)), "2026-11")
        self.assertEqual(m.month_before(date(2027, 1, 3)), "2026-12")

    def test_all_23_new(self):
        self.assertEqual(m.decide(self.new, self.old, "2026-11"), ("READY", "ALL_23_NEW_MONTHS_VERIFIED"))

    def test_no_repeat_when_generation_changes(self):
        self.assertEqual(m.decide(self.new, self.new, "2026-11"), ("NO_CHANGE", "TARGET_MONTH_ALREADY_PUBLISHED"))

    def test_missing_city_month(self):
        self.new["0"]["months"].pop()
        self.assertEqual(m.decide(self.new, self.old, "2026-11")[1], "PREVIOUS_MONTH_NOT_VERIFIED_FOR_23")

    def test_partial_published(self):
        self.old["0"]["months"].append({"ym": "2026-11"})
        self.assertEqual(m.decide(self.new, self.old, "2026-11")[1], "PARTIAL_PRIOR_PUBLICATION")

    def test_removed_historical_month(self):
        self.new["0"]["months"].pop(0)
        self.assertEqual(m.decide(self.new, self.old, "2026-11")[1], "PUBLISHED_COVERAGE_REGRESSION")

    def test_city_scope_drift(self):
        self.new["0"]["type"] = "raion_proxy"
        self.assertEqual(m.decide(self.new, self.old, "2026-11")[1], "CITY_SCOPE_DRIFT")

    def test_city_membership(self):
        self.new.pop("0")
        with self.assertRaisesRegex(ValueError, "CITY_MEMBERSHIP_DRIFT"):
            m.decide(self.new, self.old, "2026-11")

    def test_git_blob(self):
        self.assertEqual(m.blob(b"hello\n"), "ce013625030ba8dba906f756967f9e9ca394464a")


if __name__ == "__main__":
    unittest.main()
