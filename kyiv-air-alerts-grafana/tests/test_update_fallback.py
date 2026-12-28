from datetime import datetime
import json
from pathlib import Path
from unittest.mock import patch
import sys
import tempfile
import unittest

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import update_data as u


class Municipal404Session:
    def get(self, url, **kwargs):
        response = requests.Response()
        response.status_code = 404
        response.reason = "Not Found"
        response.url = url
        response._content = b""
        response._content_consumed = True
        return response


class MunicipalFallbackRegressionTest(unittest.TestCase):
    def test_404_preserves_committed_history_and_builds_output(self):
        committed_rows = [
            {
                "start": "2026-09-23T10:00:00+03:00",
                "end": "2026-09-23T11:00:00+03:00",
                "source": "official_json",
            },
            {
                "start": "2026-09-24T12:00:00+03:00",
                "end": "2026-09-24T13:00:00+03:00",
                "source": "kyiv_digital_live",
            },
        ]

        with tempfile.TemporaryDirectory() as tmpdir:
            fallback_path = Path(tmpdir) / "alerts_combined.json"
            fallback_path.write_text(
                json.dumps(committed_rows, ensure_ascii=False), encoding="utf-8"
            )

            with patch.object(u.time_module, "sleep"):
                historical, mode, warning = u.load_historical_base(
                    Municipal404Session(), fallback_path
                )

        self.assertEqual(mode, "committed_alerts_combined_fallback")
        self.assertIn("404", warning or "")
        self.assertEqual(len(historical), len(committed_rows))
        self.assertEqual(
            [(a.start.isoformat(), a.end.isoformat(), a.source) for a in historical],
            [(row["start"], row["end"], row["source"]) for row in committed_rows],
        )

        live = [
            u.Alert(
                datetime(2026, 9, 24, 12, 0, tzinfo=u.TZ),
                datetime(2026, 9, 24, 13, 0, tzinfo=u.TZ),
                "kyiv_digital_live",
            ),
            u.Alert(
                datetime(2026, 9, 25, 14, 0, tzinfo=u.TZ),
                datetime(2026, 9, 25, 15, 0, tzinfo=u.TZ),
                "kyiv_digital_live",
            ),
        ]
        merged, added = u.merge_sources(historical, live)

        self.assertEqual(added, 1)
        self.assertEqual(len(merged), 3)
        self.assertEqual(
            [(a.start.isoformat(), a.end.isoformat(), a.source) for a in merged[:2]],
            [(row["start"], row["end"], row["source"]) for row in committed_rows],
        )

        output = u.build_outputs(
            merged,
            datetime(2026, 9, 27, 10, 0, tzinfo=u.TZ),
            {"historical_base_mode": mode},
        )
        self.assertEqual(output["meta"]["analysis_end"], "2026-09-26")
        self.assertEqual(output["daily28"][-1]["date"], "2026-09-26")
        self.assertEqual(len(output["daily28"]), 28)
        json.dumps(output)

    def test_live_html_parser_after_municipal_fallback(self):
        html = """<ul>
          <li>15:00 25.09.26 Відбій тривоги</li>
          <li>14:00 25.09.26 Повітряна тривога</li>
        </ul>"""
        alerts, events = u.parse_live_history(html)
        self.assertEqual(len(alerts), 1)
        self.assertEqual(len(events), 2)
        self.assertEqual(alerts[0].start, datetime(2026, 9, 25, 14, tzinfo=u.TZ))
        self.assertEqual(alerts[0].end, datetime(2026, 9, 25, 15, tzinfo=u.TZ))

    def test_secondary_download_and_validation_after_404(self):
        committed = [{"start":"2026-09-23T10:00:00+03:00","end":"2026-09-23T11:00:00+03:00","source":"official_json"}]
        source = [{"dateTimeStart":"2026-09-23T10:00:00","dateTimeEnd":"2026-09-23T11:00:00","type":"Повітряна тривога","uid":"1","CATUTTC":"UA80000000000093317"}]
        raw = json.dumps(source).encode()
        class Session:
            def __init__(self): self.calls = []
            def get(self, url, **kwargs):
                self.calls.append(url)
                r = requests.Response()
                r.url = url
                r._content_consumed = True
                r._content = b""
                if url == u.OFFICIAL_JSON_URL:
                    r.status_code = 404
                elif url == u.MUNICIPAL_FILE_URL:
                    r.status_code = 302
                    r.headers["Location"] = "https://minio.kyivcity.gov.ua/example.json"
                else:
                    r.status_code = 200
                    r._content = raw
                return r
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "combined.json"
            f.write_text(json.dumps(committed))
            evidence = {}
            session = Session()
            alerts, mode, warning = u.load_historical_base(session, f, municipal_evidence=evidence)
            self.assertEqual(mode, "municipal_open_data")
            self.assertIsNone(warning)
            self.assertEqual(len(alerts), 1)
            self.assertEqual(evidence["download_url"], u.MUNICIPAL_FILE_URL)
            self.assertEqual(evidence["raw"], raw)
            self.assertEqual(session.calls, [u.OFFICIAL_JSON_URL,u.MUNICIPAL_FILE_URL,"https://minio.kyivcity.gov.ua/example.json"])

    def test_wrong_scope_and_redirect_fail_closed(self):
        committed = [{"start":"2026-09-23T10:00:00+03:00","end":"2026-09-23T11:00:00+03:00","source":"official_json"}]
        class Session:
            def get(self, url, **kwargs):
                r = requests.Response()
                r.url = url
                r._content_consumed = True
                if url == u.OFFICIAL_JSON_URL:
                    r.status_code = 200
                    r._content = b"[]"
                else:
                    r.status_code = 302
                    r._content = b""
                    r.headers["Location"] = "https://untrusted.invalid/foo"
                return r
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "combined.json"
            f.write_text(json.dumps(committed))
            evidence = {}
            with patch.object(u.time_module, "sleep"):
                alerts, mode, warning = u.load_historical_base(Session(), f, municipal_evidence=evidence)
            self.assertEqual(mode, "committed_alerts_combined_fallback")
            self.assertEqual(len(alerts), 1)
            self.assertEqual(evidence, {})
            self.assertIn("ValueError", warning)


if __name__ == "__main__":
    unittest.main()
