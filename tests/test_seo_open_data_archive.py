"""CSV/HTML parity and crawlability checks on the full verified archive."""
import csv
import hashlib
import json
import math
import tempfile
import unittest
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree as ET

from test_seo_full_history_archive import load_builder, SOURCE


class PageLinks(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.links = []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.links.append(dict(attrs).get("href"))


class OpenDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load_builder()
        cls.src = json.loads(SOURCE.read_bytes())
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.output = Path(cls.tmp.name)
        cls.manifest = cls.mod.generate(SOURCE, cls.output)

    def load_csv(self, kind, expected_fields):
        item = self.manifest["open_data_csv"][kind]
        path = self.output / item["path"].lstrip("/")
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), item["sha256"])
        self.assertEqual(path.stat().st_size, item["bytes"])
        with path.open(encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream)
            self.assertEqual(reader.fieldnames, expected_fields)
            rows = list(reader)
        self.assertEqual(len(rows), item["rows"])
        return rows

    def test_exact_csv_coverage_counts_seconds_and_scope(self):
        prefix = ["city_key", "city_uk", "city_en", "source_type", "district_uk", "district_en"]
        metrics = ["alert_starts", "time_under_alert_seconds", "started_alerts_full_duration_seconds",
                   "timezone", "source_generated_at"]
        monthly = self.load_csv("monthly", prefix + ["month", "days_covered"] + metrics)
        daily = self.load_csv("daily", prefix + ["date"] + metrics)
        self.assertEqual(len(monthly), self.src["meta"]["verified_full_metric_months"])
        m = {(r["city_key"], r["month"]): r for r in monthly}
        d = {(r["city_key"], r["date"]): r for r in daily}
        self.assertEqual(len(m), len(monthly))
        self.assertEqual(len(d), len(daily))
        self.assertEqual({key[0] for key in m}, set(self.src["cities"]))
        expected_days = set()
        expected_months = set()
        zero_days = 0
        for slug, series in self.src["cities"].items():
            labels = self.mod.CITIES[slug]
            identity = [slug, labels[0], labels[1], series["source_type"], labels[2] or "", labels[3] or ""]
            first = date.fromisoformat(series["start"])
            for ym in series["verified_metric_months"]:
                expected_months.add((slug, ym))
                mr = m[(slug, ym)]
                days = self.mod.month_dates(ym)
                self.assertEqual(int(mr["days_covered"]), len(days))
                self.assertEqual([mr[k] for k in prefix], identity)
                self.assertEqual(mr["timezone"], "Europe/Kyiv")
                self.assertEqual(mr["source_generated_at"], self.src["meta"]["generated_at"])
                counts, seconds, started = [], [], []
                for day in days:
                    key = (slug, day.isoformat())
                    expected_days.add(key)
                    row = d[key]
                    self.assertEqual([row[k] for k in prefix], identity)
                    self.assertEqual(row["timezone"], mr["timezone"])
                    self.assertEqual(row["source_generated_at"], mr["source_generated_at"])
                    i = (day-first).days
                    n = int(row["alert_starts"])
                    s = float(row["time_under_alert_seconds"])
                    a = float(row["started_alerts_full_duration_seconds"])
                    self.assertEqual(n, series["counts"][i])
                    self.assertEqual(s, series["daily_total_alert_duration_seconds"][i])
                    self.assertEqual(a, series["daily_started_alert_duration_seconds"][i])
                    counts.append(n)
                    seconds.append(s)
                    started.append(a)
                    zero_days += n == 0 and s == 0
                baseline = series["monthly_total_alert_duration_seconds"][ym]
                self.assertEqual(int(mr["alert_starts"]), sum(counts))
                self.assertEqual(int(mr["alert_starts"]), baseline["alerts_started"])
                self.assertEqual(float(mr["time_under_alert_seconds"]), math.fsum(seconds))
                self.assertAlmostEqual(float(mr["time_under_alert_seconds"]), baseline["seconds"], delta=.01)
                self.assertEqual(float(mr["started_alerts_full_duration_seconds"]), math.fsum(started))
                for lang_prefix in ("", "en/"):
                    markup = (self.output / lang_prefix / f"stats/{slug}/{ym}/index.html").read_text()
                    self.assertIn(f'data-month-count="{sum(counts)}"', markup)
                    self.assertIn(f'data-month-seconds="{math.fsum(seconds):.6f}"', markup)
        self.assertEqual(set(d), expected_days)
        self.assertEqual(set(m), expected_months)
        self.assertGreater(zero_days, 0)
        print(f"OPEN_DATA_CSV_PARITY_PASS: 23 cities, {len(m)} monthly rows, {len(d)} daily rows; {zero_days} verified zero days")

    def test_open_data_pages_and_static_links(self):
        ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
        sitemap = {x.text for x in ET.parse(self.output / "sitemap.xml").findall(".//"+ns+"loc")}
        self.assertEqual(self.manifest["open_data_pages_both_languages"], 2)
        for lang_prefix in ("", "en/"):
            route = "/" + lang_prefix + "stats/open-data/"
            self.assertIn(self.mod.SITE + route, sitemap)
            page = (self.output / route.lstrip("/") / "index.html").read_text()
            self.assertIn('application/ld+json', page)
            self.assertIn(self.manifest["source_generated_at"], page)
            self.assertIn("Відсутній рядок не означає нуль" if not lang_prefix else "A missing row is not a zero", page)
            for kind, item in self.manifest["open_data_csv"].items():
                self.assertIn(item["path"], PageLinks(page).links)
                self.assertIn(item["sha256"], page)
                self.assertIn(f'contentUrl": "{self.mod.SITE}{item["path"]}"', page)
            for path in (self.output / lang_prefix / "stats").rglob("index.html"):
                links = PageLinks(path.read_text()).links
                # Both languages use the same CSV paths. The selected language
                # retains its own open-data page even on deep monthly routes.
                if lang_prefix == "" and "en" in path.relative_to(self.output).parts:
                    continue
                self.assertIn(route, links, str(path))
                self.assertIn(self.mod.CSV_ROUTES["monthly"], links, str(path))
                self.assertIn(self.mod.CSV_ROUTES["daily"], links, str(path))


if __name__ == "__main__":
    unittest.main()
