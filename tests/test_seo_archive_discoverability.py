"""Read-only regression for the bilingual search-friendly archive."""
import json
import math
import re
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree as ET

from test_seo_full_history_archive import load_builder, SOURCE


class ArchiveParser(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.description = ""
        self.title = ""
        self.answer = ""
        self.h1 = ""
        self.current = None
        self.row = None
        self.rows = []
        self.hrefs = []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("title", "h1"):
            self.current = tag
        if tag == "p" and a.get("class") == "month-answer":
            self.current = "answer"
        if tag == "meta" and a.get("name") == "description":
            self.description = a["content"]
        if tag == "tr" and "data-city-month" in a:
            self.row = {"ym": a["data-city-month"]}
        if self.row is not None and tag == "td":
            if "data-city-count" in a:
                self.row["count"] = int(a["data-city-count"])
            if "data-city-seconds" in a:
                self.row["seconds"] = float(a["data-city-seconds"])
        if tag == "a":
            self.hrefs.append(a.get("href"))
            if self.row is not None:
                self.row["href"] = a["href"]

    def handle_data(self, data):
        if self.current:
            setattr(self, self.current, getattr(self, self.current) + data)

    def handle_endtag(self, tag):
        if tag == self.current or (tag == "p" and self.current == "answer"):
            self.current = None
        if tag == "tr" and self.row is not None:
            self.rows.append(self.row)
            self.row = None


def duration(seconds, lang):
    h, m = divmod(math.floor(seconds / 60 + .5), 60)
    return f"{h} год {m:02d} хв" if lang == "uk" else f"{h} h {m:02d} min"


class DiscoverabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load_builder()
        cls.source = json.loads(SOURCE.read_bytes())
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.output = Path(cls.tmp.name)
        cls.manifest = cls.mod.generate(SOURCE, cls.output)

    def test_all_city_and_month_answers(self):
        titles = set()
        total = 0
        for lang, prefix in (("uk", "/stats/"), ("en", "/en/stats/")):
            for slug, series in self.source["cities"].items():
                route = prefix + slug + "/"
                city = ArchiveParser((self.output / route.lstrip("/") / "index.html").read_text())
                months = series["verified_metric_months"]
                self.assertEqual([r["ym"] for r in city.rows], months[::-1], route)
                for row in city.rows:
                    ym = row["ym"]
                    with self.subTest(lang=lang, slug=slug, month=ym):
                        baseline = series["monthly_total_alert_duration_seconds"][ym]
                        self.assertEqual(row["count"], baseline["alerts_started"])
                        self.assertAlmostEqual(row["seconds"], baseline["seconds"], delta=.01)
                        self.assertEqual(row["href"], route + ym + "/")
                        self.assertIn(route + ym[:4] + "/", city.hrefs)
                        p = ArchiveParser((self.output / row["href"].lstrip("/") / "index.html").read_text())
                        self.assertEqual(p.title, p.h1)
                        self.assertNotIn(p.title, titles)
                        titles.add(p.title)
                        self.assertEqual(p.answer, p.description)
                        self.assertIn(str(row["count"]), p.answer)
                        self.assertIn(duration(row["seconds"], lang), p.answer)
                        self.assertIn(ym[:4], p.title)
                        month = int(ym[-2:])
                        if lang == "uk":
                            self.assertIn(self.mod.MONTHS_UK[month], p.title)
                            self.assertIn(self.mod.MONTHS_UK_LOCATIVE[month], p.answer)
                            self.assertIn("Статистика повітряних тривог", p.title)
                        else:
                            self.assertIn(self.mod.MONTHS_EN[month], p.title)
                            self.assertIn(self.mod.MONTHS_EN[month], p.answer)
                            self.assertIn("Air raid alert statistics", p.title)
                        if series["source_type"] == "raion_proxy":
                            qualifier = "районі" if lang == "uk" else "Raion"
                            self.assertIn(qualifier, p.answer)
                            self.assertIn(qualifier, p.title)
                            self.assertIn(self.mod.CITIES[slug][0 if lang == "uk" else 1], p.answer)
                        other = ("/en" + row["href"] if lang == "uk" else row["href"].removeprefix("/en"))
                        self.assertIn(other, p.hrefs)
                        total += 1
        self.assertEqual(total, self.manifest["month_pages_both_languages"])
        self.assertEqual(len(titles), total)

    def test_kyiv_august_and_ukrainian_inflection(self):
        for lang, path in (("uk", "stats/kyiv/2026-08/index.html"),
                           ("en", "en/stats/kyiv/2026-08/index.html")):
            p = ArchiveParser((self.output / path).read_text())
            self.assertIn("у Києві" if lang == "uk" else "Kyiv", p.title)
            self.assertIn("серпні 2026" if lang == "uk" else "August 2026", p.answer)
        expected = {0: "початків", 1: "початок", 2: "початки", 4: "початки",
                    5: "початків", 11: "початків", 14: "початків",
                    21: "початок", 22: "початки", 111: "початків", 121: "початок"}
        for n, word in expected.items():
            self.assertEqual(self.mod.uk_start_noun(n).split()[0], word)


if __name__ == "__main__":
    unittest.main()
