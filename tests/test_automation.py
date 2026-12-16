"""Only synthetic inputs and mocked connections. No live feeds or credentials."""
import io
import json
import os
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from curiosity import automation as auto


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
RSS, ATOM = [(EXAMPLES / name).read_bytes() for name in ("sky.xml", "lamp.xml")]
DAY = "2026-12-16"
FEED = {"name": "Moon", "url": "https://sky.example.org/feed", "section": "Night", "format": "rss"}
LAMP = {"name": "Lights", "url": "https://light.example.org/feed", "section": "City", "format": "atom"}
PROVIDER = {"PRESS_AI_KEY": "synthetic-test-only", "PRESS_AI_MODEL": "test-only",
            "PRESS_AI_URL": "https://api.example.org/v1/chat/completions"}
EDIT = {"id": 0, "summary": "测量月亮位置。", "whyRead": "改变观察角度再比较轨迹。"}


def answer(content):
    return json.dumps({"choices": [{"message": {"content": json.dumps(content)}}]}).encode()


class AutomationTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.settings = self.folder / "automation.json"
        self.output = self.folder / f"{DAY}.json"
        self.configure()
        block = patch("socket.getaddrinfo", side_effect=AssertionError("network access"))
        block.start()
        self.addCleanup(block.stop)
        capture = redirect_stderr(io.StringIO())
        self.logs = capture.__enter__()
        self.addCleanup(capture.__exit__, None, None, None)

    def configure(self, **overrides):
        self.settings.write_text(json.dumps({
            "schedule": "daily", "mode": "excerpt", "maxItems": 5, "feeds": [FEED],
            **overrides,
        }), encoding="utf-8")

    def run_issue(self, day=DAY):
        return auto.generate(self.settings, self.folder, day, self.folder)

    def issue(self):
        return json.loads(self.output.read_text("utf-8"))

    def coverage(self):
        return json.loads(self.logs.getvalue().splitlines()[-1])["coverage"]

    def test_redacted_coverage_after_partial_failure(self):
        self.configure(feeds=[FEED, LAMP, FEED])
        with patch.object(auto, "_request", side_effect=[RSS, b"malformed"]), self.assertRaises(ValueError):
            self.run_issue()
        report = self.coverage()
        self.assertEqual([report[k] for k in ("planned", "checked", "failed", "skipped")], [3, 1, 1, 1])
        self.assertEqual([f["status"] for f in report["feeds"]], ["checked", "failed", "skipped"])
        for private in [FEED["url"], FEED["name"], "malformed", "窗框"]:
            self.assertNotIn(private, self.logs.getvalue())

    def test_coverage_separates_no_update_filter_and_prescheduled_skip(self):
        self.configure(feeds=[dict(FEED, keywords=["北极光"])])
        with patch.object(auto, "_request", return_value=RSS):
            self.assertEqual(self.run_issue(), 0)
            self.assertEqual(self.coverage()["noUpdate"], 0)
            self.assertEqual(self.coverage()["feeds"][0]["matched"], 0)
            self.assertEqual(self.run_issue("2026-12-18"), 0)
            self.assertEqual(self.coverage()["noUpdate"], 1)
            self.configure(schedule="weekly")
            self.assertEqual(self.run_issue(), 0)
            self.assertEqual(self.coverage()["skipped"], 1)

    def test_daily_filters_sorts_and_deduplicates(self):
        self.configure(feeds=[dict(FEED, keywords=["月亮"]), LAMP, FEED])
        with patch.object(auto, "_request", side_effect=[RSS, ATOM, RSS]) as request:
            self.assertEqual(self.run_issue(), 3)
            self.assertEqual(self.run_issue(), 0)
            self.assertEqual(request.call_count, 3)
        issue = self.issue()
        self.assertEqual(issue["date"], DAY)
        self.assertEqual([item["section"] for item in issue["articles"]], ["Night", "City", "Night"])
        self.assertTrue(issue["articles"][0]["summary"].startswith("订阅摘录"))
        self.assertEqual(issue["articles"][1]["sourceUrl"], LAMP["url"])
        with patch.object(auto, "_request", return_value=RSS.replace(b"/window", b"/window?utm_id=test")):
            self.configure()
            self.assertEqual(self.run_issue("2026-12-17"), 0)
            self.assertFalse((self.folder / "2026-12-17.json").exists())

    def test_stale_future_and_no_matching_candidates(self):
        with patch.object(auto, "_request", return_value=RSS):
            self.assertEqual(self.run_issue("2026-12-14"), 0)
            self.assertEqual(self.run_issue("2026-12-18"), 0)
            self.configure(feeds=[dict(FEED, keywords=["森林"])])
            self.assertEqual(self.run_issue(), 0)
        self.assertFalse(self.output.exists())

    def test_weekly_only_on_sunday_and_cap(self):
        self.configure(schedule="weekly", maxItems=1)
        with patch.object(auto, "_request", return_value=RSS) as request:
            self.assertEqual(self.run_issue(), 0)
            self.assertEqual(self.run_issue("2026-12-20"), 1)
            request.assert_called_once_with(FEED["url"])

    def test_reject_bad_settings_before_request(self):
        for overrides in [{"mode": "invalid"}, {"schedule": None}, {"maxItems": True},
                          {"maxItems": 26}, {"feeds": []}, {"unknown": []},
                          {"feeds": [dict(FEED, format="json")]}, {"mode": "ai"}]:
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                self.configure(**overrides)
                self.run_issue()
        for url in ["http://example.org/", "https://user@example.org/",
                    "https://example.org:8080/", "https://example.org/?token=test"]:
            self.configure(feeds=[dict(FEED, url=url)])
            with self.assertRaises(ValueError):
                self.run_issue()

    def test_never_overwrite_and_never_publish_partial_feed_set(self):
        self.configure(feeds=[FEED, LAMP])
        with patch.object(auto, "_request", side_effect=[RSS, b"<bad/>"]), self.assertRaises(ValueError):
            self.run_issue()
        self.assertFalse(self.output.exists())
        self.output.write_bytes(b"existing")
        with self.assertRaises(ValueError):
            auto.generate(self.settings, self.output, DAY)
        self.assertEqual(self.output.read_bytes(), b"existing")

    def test_reject_nonpublic_addresses(self):
        for address in ("127.0.0.1", "0.0.0.0", "192.168.0.1", "169.254.169.254", "224.0.0.1"):
            with patch("socket.getaddrinfo", return_value=[((address, 443),)]), \
                    patch("socket.socket", side_effect=AssertionError("connect")), self.assertRaises(ValueError):
                auto._request(FEED["url"])

    def test_tls_uses_checked_address_and_original_hostname(self):
        # Simulate a public address without contacting any network.
        address = ("192.0.2.1", 443)
        with patch("socket.getaddrinfo", return_value=[(address,)]) as dns, \
                patch.object(auto.ipaddress, "ip_address") as ip, \
                patch("socket.socket") as sock, patch("ssl.create_default_context") as ctx:
            ip.return_value.is_multicast = ip.return_value.is_reserved = False
            ip.return_value.is_global = True
            connection = auto._PublicHTTPS("sky.example.org", timeout=10)
            connection.connect()
            dns.assert_called_once()
            raw = sock.return_value.__enter__.return_value
            raw.connect.assert_called_once_with(address)
            ctx.return_value.wrap_socket.assert_called_once_with(raw, server_hostname="sky.example.org")
            connection.close()

    def test_invalid_or_missing_ai_settings_stop_before_request(self):
        self.configure(mode="ai", brief="请关注夜晚。")
        for env in [{}, dict(PROVIDER, PRESS_AI_URL="https://api.example.org/v1?private=test"),
                    dict(PROVIDER, PRESS_AI_KEY="newline\nhere")]:
            with patch.dict(os.environ, env, clear=True), self.assertRaises(ValueError):
                self.run_issue()

    def test_redirect_and_transfer_limits(self):
        with patch.object(auto, "_PublicHTTPS") as connection:
            response = connection.return_value.getresponse.return_value.__enter__.return_value
            response.status = 302
            with self.assertRaisesRegex(ValueError, "302"):
                auto._request(FEED["url"])
            response.status = 200
            response.read1.side_effect = [b"x" * 2097152, b"x"]
            with self.assertRaisesRegex(ValueError, "transfer"):
                auto._request(FEED["url"])
            response.length = 0
            response.read1.side_effect = [b"ok", b""]
            self.assertEqual(auto._request(FEED["url"]), b"ok")

    @patch.dict(os.environ, PROVIDER)
    def test_ai_sends_only_excerpts_and_preserves_attribution(self):
        self.configure(mode="ai", brief="请关注夜晚。")
        with patch.object(auto, "_request", side_effect=[RSS, answer([EDIT])]) as request:
            self.assertEqual(self.run_issue(), 1)
            self.assertEqual(request.call_args_list[0].kwargs, {})
            self.assertEqual(request.call_args.args[0], PROVIDER["PRESS_AI_URL"])
            payload = request.call_args.kwargs["body"].decode()
            for private in [PROVIDER["PRESS_AI_KEY"], FEED["url"], "https://sky.example.net/window"]:
                self.assertNotIn(private, payload)
            self.assertIn("请关注夜晚", payload)
        row, = self.issue()["articles"]
        self.assertEqual(row["summary"], EDIT["summary"])
        self.assertEqual(row["source"], FEED["name"])
        self.assertEqual(row["url"], "https://sky.example.net/window")

    @patch.dict(os.environ, PROVIDER)
    def test_ai_rejects_generic_or_unsubstantiated_edits(self):
        self.configure(mode="ai", brief="请关注夜晚。")
        for edits in [[dict(EDIT, whyRead="这篇文章非常值得阅读")],
                      [dict(EDIT, whyRead="窗框给月亮做了一把尺！")],
                      [dict(EDIT, whyRead="改变观察角度后，先核对这 87 组数据。")],
                      [dict(EDIT, summary="本文 TODO 待补充")],
                      [dict(EDIT, summary="查看 https://sky.example.org/")],
                      [EDIT, dict(EDIT, id=1)]]:
            with patch.object(auto, "_request", side_effect=[RSS, answer(edits)]), self.assertRaises(ValueError):
                self.run_issue()
            self.assertFalse(self.output.exists())
            self.assertEqual(self.coverage()["checked"], 1)

    @patch.dict(os.environ, PROVIDER)
    def test_invalid_ai_reply_fails_closed(self):
        self.configure(mode="ai", brief="Keep it short")
        for edits in [[EDIT, EDIT], [dict(EDIT, id=False)], [dict(EDIT, id=2)],
                      [dict(EDIT, url=FEED["url"])], [dict(EDIT, whyRead="")],
                      [dict(EDIT, summary=PROVIDER["PRESS_AI_KEY"])]]:
            with patch.object(auto, "_request", side_effect=[RSS, answer(edits)]), self.assertRaises(ValueError):
                self.run_issue()
            self.assertFalse(self.output.exists())
        with patch.object(auto, "_request", side_effect=[RSS, answer([])]):
            self.assertEqual(self.run_issue(), 0)
        self.assertFalse(self.output.exists())

    def test_cli_redacts_errors(self):
        errors = io.StringIO()
        with patch.object(auto, "_request", side_effect=ValueError("private details")), redirect_stderr(errors):
            code = auto.main(["--settings", str(self.settings), "--output", str(self.output), "--date", DAY])
        self.assertEqual(code, 1)
        self.assertNotIn("private details", errors.getvalue())
