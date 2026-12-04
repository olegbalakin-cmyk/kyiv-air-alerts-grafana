"""Verify every visible comparison against the same-city verified monthly totals."""
import calendar
import json
import math
import tempfile
import unittest
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path

from test_seo_full_history_archive import load_builder, SOURCE


class ComparisonParser(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.rows = []
        self.row = None
        self.cell = None
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "tr" and "data-comparison" in a:
            self.row = {"attrs": a, "cells": [], "links": []}
        if self.row is not None and tag in ("td", "th"):
            self.cell = {"attrs": a, "text": ""}
        if self.row is not None and tag == "a":
            self.row["links"].append(a.get("href"))

    def handle_data(self, data):
        if self.cell is not None:
            self.cell["text"] += data

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.cell is not None:
            self.row["cells"].append(self.cell)
            self.cell = None
        if tag == "tr" and self.row is not None:
            self.rows.append(self.row)
            self.row = None


class MonthComparisonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load_builder()
        cls.src = json.loads(SOURCE.read_bytes())
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.output = Path(cls.tmp.name)
        cls.manifest = cls.mod.generate(SOURCE, cls.output)

    def test_every_bilingual_month_compares_only_exact_verified_periods(self):
        pages = present = absent = 0
        for lang, prefix in (("uk", "stats"), ("en", "en/stats")):
            for slug, series in self.src["cities"].items():
                available = set(series["verified_metric_months"])
                totals = series["monthly_total_alert_duration_seconds"]
                for ym in available:
                    pages += 1
                    target = totals[ym]
                    path = self.output / prefix / slug / ym / "index.html"
                    markup = path.read_text()
                    parsed = ComparisonParser(markup)
                    self.assertEqual(len(parsed.rows), 2)
                    first = date.fromisoformat(ym + "-01")
                    references = [("previous-month", (first-timedelta(days=1)).isoformat()[:7]),
                                  ("previous-year", f"{first.year-1:04d}-{first.month:02d}")]
                    for row, (kind, ref) in zip(parsed.rows, references):
                        with self.subTest(lang=lang, city=slug, month=ym, ref=ref):
                            attrs, cells = row["attrs"], row["cells"]
                            self.assertEqual(attrs["data-comparison"], kind)
                            self.assertEqual(attrs["data-reference-month"], ref)
                            self.assertIn(str(int(ref[:4])), cells[0]["text"])
                            if ref not in available:
                                absent += 1
                                self.assertEqual(attrs["data-status"], "unavailable")
                                self.assertEqual(len(cells), 2)
                                self.assertEqual(cells[1]["attrs"]["colspan"], "4")
                                self.assertIn("Немає повних перевірених даних" if lang=="uk" else
                                              "No verified full-month data", cells[1]["text"])
                                self.assertFalse(row["links"])
                                continue
                            present += 1
                            baseline = totals[ref]
                            self.assertEqual(attrs["data-status"], "verified")
                            self.assertEqual(len(cells), 5)
                            self.assertEqual(row["links"], ["/"+prefix+"/"+slug+"/"+ref+"/"])
                            self.assertEqual(int(cells[1]["attrs"]["data-baseline-count"]), baseline["alerts_started"])
                            self.assertEqual(cells[1]["text"], str(baseline["alerts_started"]))
                            self.assertEqual(int(cells[2]["attrs"]["data-delta-count"]),
                                             target["alerts_started"]-baseline["alerts_started"])
                            self.assertAlmostEqual(float(cells[3]["attrs"]["data-baseline-seconds"]),
                                                   baseline["seconds"], delta=.01)
                            self.assertAlmostEqual(float(cells[4]["attrs"]["data-delta-seconds"]),
                                                   target["seconds"]-baseline["seconds"], delta=.02)
                            for current, previous, cell in (
                                (target["alerts_started"], baseline["alerts_started"], cells[2]),
                                (target["seconds"], baseline["seconds"], cells[4])):
                                if previous == 0:
                                    self.assertIn("нульова база" if lang=="uk" else "zero baseline", cell["text"])
                                    self.assertNotIn("%", cell["text"])
                                else:
                                    pct = (current-previous)/previous*100
                                    if abs(pct) >= .05:
                                        sign = "+" if pct > 0 else "−" if pct < 0 else ""
                                        value = f"{abs(pct):.1f}"
                                        if lang == "uk": value = value.replace(".", ",")
                                        self.assertIn("(" + sign + value + "%)", cell["text"])
        self.assertEqual(pages, self.manifest["month_pages_both_languages"])
        self.assertEqual(present+absent, 2*pages)
        self.assertGreater(present, 0)
        self.assertGreater(absent, 0)
        print(f"MONTH_COMPARISONS_PASS: {pages} bilingual pages; {present} verified and {absent} unavailable comparisons")

    def test_edge_cases(self):
        mod = self.mod
        self.assertEqual(mod.comparison_periods("2026-01"),
                         (("previous-month", "2025-12"), ("previous-year", "2025-01")))
        self.assertEqual(mod.comparison_delta(15, 10, "uk"), "+5 (+50,0%)")
        self.assertEqual(mod.comparison_delta(0, 10, "en"), "−10 (−100.0%)")
        self.assertEqual(mod.comparison_delta(0, 0, "uk"), "0 (нульова база)")
        self.assertEqual(mod.comparison_delta(4, 0, "en"), "+4 (zero baseline)")
        self.assertEqual(mod.comparison_delta(3600, 7200, "en", True), "−1 h 00 min (−50.0%)")
        self.assertEqual(mod.comparison_delta(7200, 7200, "uk", True), "0 год 00 хв (0,0%)")
        self.assertIn("under 1 min", mod.comparison_delta(100001, 100000, "en", True))
        current = {"ym":"2026-03", "count":2, "seconds":120}
        older = {"ym":"2026-01", "count":1, "seconds":60}
        row = ComparisonParser(mod.month_comparison("kyiv","en",current,{older["ym"]:older})).rows
        self.assertTrue(all(r["attrs"]["data-status"]=="unavailable" for r in row))


if __name__ == "__main__":
    unittest.main()
