"""Redacted, network-free editorial checks over entirely fictional issues."""
import io
import json
import unittest
from contextlib import redirect_stdout
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from curiosity.quality import audit, main, prose_checks

SAMPLE = Path(__file__).resolve().parents[1] / "examples/press.json"


class QualityTests(unittest.TestCase):
    def setUp(self):
        fixture = TemporaryDirectory()
        self.addCleanup(fixture.cleanup)
        self.history = Path(fixture.name) / "issues"
        self.history.mkdir()
        self.packet = json.loads(SAMPLE.read_text("utf-8"))
        self.issue = self.packet["issue"]
        self.rows = self.issue["articles"]
        blocked = patch("socket.getaddrinfo", side_effect=AssertionError("network access"))
        blocked.start()
        self.addCleanup(blocked.stop)

    def codes(self, history=None):
        return {entry["code"] for entry in audit(self.packet, history)["findings"]}

    def test_sample_report_and_strict_mode(self):
        for strict in (False, True):
            with redirect_stdout(io.StringIO()) as stdout:
                status = main(["--input", str(SAMPLE), "--checklist"] + (["--strict"] if strict else []))
            self.assertEqual(status, int(strict))
            report = json.loads(stdout.getvalue())
            self.assertEqual(report["errors"], 0)
            self.assertEqual(report["stats"]["sourceHosts"], 3)
            self.assertTrue(report["checklist"])
            self.assertIn("example_url", [f["code"] for f in report["findings"]])
            for private in (self.packet["paper"]["name"], self.rows[0]["url"], self.rows[1]["title"]):
                self.assertNotIn(private, stdout.getvalue())

    def test_unreadable_packet_returns_error_without_echo(self):
        bad = self.history / "private-name.json"
        bad.write_text("secret editorial text", encoding="utf-8")
        with redirect_stdout(io.StringIO()) as stdout:
            self.assertEqual(main(["--input", str(bad)]), 1)
        self.assertEqual(json.loads(stdout.getvalue())["errors"], 1)
        self.assertNotIn("private-name", stdout.getvalue())
        self.assertNotIn("secret editorial", stdout.getvalue())

    def test_redact_secret_url_and_report_homepage(self):
        self.rows[0]["url"] += "?token=fake-private-test"
        self.rows[1]["url"] = self.rows[1]["sourceUrl"]
        self.assertTrue({"unsafe_url", "homepage"} <= self.codes())
        report = audit(self.packet)
        self.assertGreater(report["errors"], 0)
        self.assertNotIn("fake-private", json.dumps(report))

    def test_issue_dates(self):
        self.rows[0]["date"] = "2026-12-17"
        self.rows[1]["date"] = "2026-11-16"
        self.assertTrue({"invalid_date", "older_source"} <= self.codes())
        self.issue["date"] = "2026-02-29"
        self.assertIn("invalid_date", self.codes())

    def test_reason_and_evidence_heuristics(self):
        self.rows[0]["whyRead"] = "比较前后 28 次水位记录，能否识别每天的涨潮线？"
        self.rows[1]["whyRead"] = self.rows[1]["summary"] + " ！"
        self.rows[2]["summary"] = "TODO"
        self.assertTrue({"new_number", "copied_reason", "placeholder", "weak_summary"} <= self.codes())
        self.assertNotIn("new_number", prose_checks(self.rows[0], "水位记录有 28 次。"))
        self.rows[0]["whyRead"] = "This article is very interesting and useful."
        self.rows[1]["whyRead"] = "非常有价值，值得一读。"
        self.assertEqual(sum(f["code"] == "generic_reason" for f in audit(self.packet)["findings"]), 2)

    def test_date_and_scope_are_prompts_for_review(self):
        self.rows[0]["summary"] = "12月14日，街角组记录到行人数量发生变化。"
        self.rows[1]["summary"] = "街角组连续两晚记录灯下的人数。"
        self.assertTrue({"event_date", "claim_scope"} <= self.codes())
        self.assertEqual(audit(self.packet)["errors"], 0)

    def test_repeated_event_and_source_concentration(self):
        self.rows[0]["title"] = "沿岸的十座新灯塔今晚同时亮灯"
        self.rows[1]["title"] = "沿岸的十座新灯塔今晚同时亮灯！"
        self.rows.append(dict(self.rows[1], url="https://studio.example.org/new"))
        for row in self.rows:
            row["sourceUrl"] = "https://studio.example.org/"
        self.assertTrue({"similar_event", "source_concentration", "repeated_reason"} <= self.codes())

    def test_history_deduplication_and_idempotent_repeat(self):
        path = self.history / (self.issue["date"] + ".json")
        path.write_text(json.dumps(self.issue), encoding="utf-8")
        self.assertNotIn("repeated_url", self.codes(self.history))
        self.rows[0]["url"] += "?utm_campaign=test#headline"
        self.assertIn("same_date", self.codes(self.history))
        self.issue["date"] = "2026-12-17"
        self.assertTrue({"similar_event", "repeated_url"} <= self.codes(self.history))
        path.write_text("not-json", encoding="utf-8")
        self.assertIn("invalid_history", self.codes(self.history))

    def test_same_edition_duplicate_originals(self):
        self.rows.append(deepcopy(self.rows[1]))
        self.assertIn("repeated_url", self.codes())
        self.assertGreater(audit(self.packet)["errors"], 0)
