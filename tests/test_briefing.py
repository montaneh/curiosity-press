"""Synthetic newsroom cases. Exercise the real feed and model adapters behind a mock transport."""
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from datetime import datetime
import io
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from curiosity import automation, briefing, press


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
PACKET = press.read(EXAMPLES / "press.json")
DAY = "2026-12-16"
RSS = (EXAMPLES / "sky.xml").read_bytes()
ATOM = (EXAMPLES / "lamp.xml").read_bytes()
ROOF = dict(name="屋顶手记", url="https://sky.example.org/feed.xml", section="观星", format="rss")
STREET = dict(name="街道光线", url="https://light.example.org/atom.xml", section="夜行", format="atom")
MANUAL = dict(name="手绘地图", url="https://draw.example.org/", section="城市", format="manual")
ENV = dict(PRESS_AI_KEY="mock-secret-value", PRESS_AI_URL="https://api.example.org/chat",
           PRESS_AI_MODEL="example")


def answer(rows):
    return json.dumps({"choices": [{"message": {"content": json.dumps(rows)}}]}).encode()


class BriefingTests(unittest.TestCase):
    def setUp(self):
        self.profile = dict(paper=deepcopy(PACKET["paper"]), interests="城市夜色", rules="具体的观察方法。",
                            sources=[dict(ROOF), dict(STREET)], mode="excerpt", schedule="daily",
                            time="08:30", maxItems=10)
        # Tests must never fall back to local network settings.
        for stop in [patch("socket.getaddrinfo", side_effect=AssertionError("no DNS")),
                     patch.dict(os.environ, {}, clear=True)]:
            stop.start()
            self.addCleanup(stop.stop)

    def test_modes_and_shapes(self):
        for mode in ("agent", "excerpt", "ai"):
            profile = dict(self.profile, mode=mode)
            if mode == "agent":
                profile.update(maxItems=100, sources=[MANUAL, ROOF, STREET])
            before = deepcopy(profile)
            self.assertIsNone(briefing.validate(profile))
            self.assertEqual(profile, before)
        for update in (dict(mode="chat"), dict(mode="agent", maxItems=101), dict(maxItems=True),
                       dict(maxItems=1.2), dict(maxItems=26), dict(maxItems=0), dict(schedule="monthly"),
                       dict(interests=" "), dict(rules=None), dict(apiKey="test"), dict(sources=[]),
                       dict(sources=[MANUAL]), dict(sources=[ROOF] * 13), dict(paper={"name": "x"}),
                       dict(mode="ai", interests="x"*2400, rules="x"*700)):
            with self.subTest(fields=list(update)), self.assertRaises(ValueError):
                briefing.validate(dict(self.profile, **update))
        for update in (dict(name=" "), dict(section=""), dict(keywords=[""]), dict(keywords=["A", "a"]),
                       dict(keywords="Moon"), dict(format="html"), dict(url="http://sky.example.org/feed"),
                       dict(url="https://sky.example.org/feed#x"), dict(secret="x")):
            with self.subTest(fields=list(update)), self.assertRaises(ValueError):
                briefing.validate(dict(self.profile, sources=[dict(ROOF, **update)]))

    def test_local_due_boundaries(self):
        at = datetime(2026, 12, 16, 8, 30)
        self.assertFalse(briefing.due(self.profile, at.replace(minute=29, second=59)))
        self.assertTrue(briefing.due(self.profile, at))
        self.assertTrue(briefing.due(self.profile, at.replace(hour=23)))
        weekly = dict(self.profile, schedule="weekly")
        self.assertFalse(briefing.due(weekly, at))
        self.assertTrue(briefing.due(weekly, at.replace(day=20)))
        self.assertFalse(briefing.due(weekly, at.replace(day=20, hour=7)))
        for time in ("24:00", "8:30", "08:60", "00:00:00", "08:30 ", "08:30\n", None, True):
            with self.subTest(time=time), self.assertRaises(ValueError):
                briefing.validate(dict(self.profile, time=time))

    def test_private_guide_example_roundtrip(self):
        guide = (EXAMPLES.parent / "docs" / "BRIEFING.md").read_text(encoding="utf-8")
        profile, response = [json.loads(block.split("```")[0]) for block in guide.split("```json")[1:]]
        briefing.validate(profile)
        briefing.check_material(response["issue"])
        self.assertEqual(len(response["coverage"]), len(profile["sources"]))
        press.from_packet({"paper": profile["paper"], "issue": response["issue"]})

    def test_secrets_and_nonpublic_links_rejected_offline(self):
        for url in ("https://name:pass@example.org/", "https://example.org/a?api_key=hidden",
                    "https://example.org/#access_token=hidden", "https://example.org/?%74oken=hidden",
                    "https://example.org/?session_id=hidden", "https://127.0.0.1/", "https://[::1]/",
                    "http://localhost/", "https://example.internal/", "file:///tmp/example"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                briefing.validate(dict(self.profile, mode="agent", sources=[dict(MANUAL, url=url)]))
        for rules in ("Authorization: Bearer never-log-it", "API_KEY=never-log-it",
                      "请用 sk-fake-token-for-testing", "https://name:pass@example.org/"):
            with self.assertRaises(ValueError):
                briefing.validate(dict(self.profile, rules=rules))
        self.profile["paper"]["support"] = dict(label="支持", url="https://support.example.org/?cookie=abc")
        with self.assertRaises(ValueError):
            briefing.validate(self.profile)

    def test_material_covers_text_original_home_and_image(self):
        self.assertIsNone(briefing.check_material(PACKET["issue"]))
        self.assertIsNone(briefing.check_material(dict(date=DAY, articles=[])))
        for update in (dict(url="https://localhost/"), dict(sourceUrl="http://127.0.0.1/source"),
                       dict(image=dict(page="https://example.org/", url="https://[::1]/")),
                       dict(image=dict(page="https://example.org/?secret=value", url="https://example.org/")),
                       dict(note=dict(title="说明", text="授权 token=mock")),
                       dict(summary="Cookie: private-value")):
            row = dict(PACKET["issue"]["articles"][0], **update)
            with self.subTest(fields=list(update)), self.assertRaises(ValueError):
                briefing.check_material(dict(date=DAY, articles=[row]))

    def test_agent_prompt_limits_promotes_verification_and_never_connects(self):
        profile = dict(self.profile, mode="agent", sources=[MANUAL, ROOF, STREET])
        history = [deepcopy(PACKET["issue"])]
        history[0]["articles"][0]["summary"] = "EARLIER_FULL_TEXT"
        profile["paper"]["support"] = dict(label="支持", url="https://support.example.org/")
        with patch.object(automation, "_request") as request:
            prompt = briefing.agent_prompt(profile, "2026-12-17", history)
            for text in ("checked", "failed", "skipped", '"issue"', '"coverage"', "2026-12-17",
                         "whyRead", "原文", "发布日期", "https://station.example.org/steps"):
                self.assertIn(text, prompt)
            data = json.loads(prompt.splitlines()[-1])
            self.assertEqual(data["sources"], profile["sources"])
            self.assertEqual(data["interests"], profile["interests"])
            self.assertEqual(data["rules"], profile["rules"])
            self.assertNotIn("EARLIER_FULL_TEXT", prompt)
            self.assertNotIn("support.example.org", prompt)
            with self.assertRaises(briefing.CollectionError) as err:
                briefing.collect(profile, "2026-12-17", history)
            self.assertEqual(err.exception.coverage["skipped"], 3)
            request.assert_not_called()
        history[0]["articles"] *= 30
        prompt = briefing.agent_prompt(profile, "2026-12-17", history)
        self.assertLess(len(prompt), 16000)
        with self.assertRaises(ValueError):
            briefing.agent_prompt(profile, DAY, history)

    def test_invalid_date_history_and_provider_stop_before_network(self):
        with patch.object(automation, "_request") as request:
            for day, history in [("2026-02-29", []), ("20261216", []), (DAY, [{}]),
                                 (DAY, [dict(date="2026-13-10", articles=[])]), (DAY, None)]:
                with self.assertRaises(briefing.CollectionError) as caught:
                    briefing.collect(self.profile, day, history)
                self.assertEqual(caught.exception.coverage["skipped"], 2)
            with self.assertRaises(briefing.CollectionError) as caught:
                briefing.collect(dict(self.profile, mode="ai"), DAY, [])
            self.assertEqual(caught.exception.coverage["checked"], 0)
            for cfg, history in [(self.profile, [PACKET["issue"]]), (dict(self.profile, schedule="weekly"), [])]:
                issue, report = briefing.collect(cfg, DAY, history)
                self.assertIsNone(issue)
                self.assertEqual(report["skipped"], 2)
            request.assert_not_called()

    def test_real_rss_atom_selection_and_history(self):
        snapshot = deepcopy(self.profile)
        with patch.object(automation, "_request", side_effect=[RSS, ATOM, RSS, ATOM]):
            issue, report = briefing.collect(self.profile, DAY, [])
            self.assertEqual([item["source"] for item in issue["articles"]], ["屋顶手记", "街道光线", "屋顶手记"])
            self.assertTrue(issue["articles"][0]["summary"].startswith("订阅摘录"))
            self.assertEqual(report["checked"], 2)
            self.assertEqual(report["noUpdate"], 0)
            self.assertEqual([src["index"] for src in report["feeds"]], [1, 2])
            self.assertEqual([src["candidates"] for src in report["feeds"]], [2, 1])
            issue, report = briefing.collect(self.profile, "2026-12-17", [issue])
            self.assertIsNone(issue)
            self.assertEqual(report["noUpdate"], 2)
        self.assertEqual(self.profile, snapshot)

    def test_weekly_filter_cap_and_no_match(self):
        profile = dict(self.profile, schedule="weekly", maxItems=1, sources=[ROOF, STREET])
        with patch.object(automation, "_request", side_effect=[RSS, ATOM, RSS]):
            issue, _ = briefing.collect(profile, "2026-12-20", [])
            self.assertEqual(len(issue["articles"]), 1)
            profile["sources"] = [dict(ROOF, keywords=["冲浪"])]
            issue, report = briefing.collect(profile, "2026-12-20", [])
            self.assertIsNone(issue)
            self.assertEqual(report["noUpdate"], 0)
            self.assertEqual(report["feeds"][0]["matched"], 0)

    def test_partial_failure_redacts_and_aborts(self):
        profile = dict(self.profile, sources=[ROOF, STREET, MANUAL | {"format": "atom"}])
        logs = io.StringIO()
        with patch.object(automation, "_request", side_effect=[RSS, OSError("hidden-value")]), \
                redirect_stdout(logs), redirect_stderr(logs), self.assertRaises(briefing.CollectionError) as caught:
            briefing.collect(profile, DAY, [])
        report = caught.exception.coverage
        self.assertEqual([report[k] for k in ("planned", "checked", "failed", "skipped")], [3, 1, 1, 1])
        self.assertEqual([src["status"] for src in report["feeds"]], ["checked", "failed", "skipped"])
        self.assertEqual(logs.getvalue(), "")
        for text in ("hidden-value", "屋顶手记", "example.org", "窗框", "夜行"):
            self.assertNotIn(text, str(caught.exception) + repr(report))

    @patch.dict(os.environ, ENV)
    def test_model_sees_only_requested_fields_and_invalid_output_aborts(self):
        profile = dict(self.profile, mode="ai", sources=[ROOF])
        article = dict(id=0, summary="测量月亮位置。", whyRead="改变观察角度再比较轨迹。")
        with patch.object(automation, "_request", side_effect=[RSS, answer([article])]) as request:
            issue, report = briefing.collect(profile, DAY, [])
            self.assertEqual(issue["articles"][0]["url"], "https://sky.example.net/window")
            self.assertEqual(issue["articles"][0]["whyRead"], article["whyRead"])
            self.assertEqual(report["checked"], 1)
            body = request.call_args.kwargs["body"].decode()
            for text in [profile["interests"], profile["rules"]]:
                self.assertIn(text, body)
            for text in (ENV["PRESS_AI_KEY"], ROOF["url"], profile["paper"]["name"]):
                self.assertNotIn(text, body)
        with patch.object(automation, "_request", side_effect=[RSS, answer([])]):
            self.assertIsNone(briefing.collect(profile, DAY, [])[0])
        with patch.object(automation, "_request", side_effect=[RSS, answer([dict(article, id=12)])]), \
                self.assertRaises(briefing.CollectionError) as caught:
            briefing.collect(profile, DAY, [])
        self.assertEqual(caught.exception.coverage["checked"], 1)
        self.assertNotIn(ENV["PRESS_AI_KEY"], str(caught.exception))

    @patch.dict(os.environ, ENV)
    def test_secret_in_candidate_stops_before_ai_call(self):
        profile = dict(self.profile, mode="ai", sources=[ROOF])
        rss = RSS.replace(b"<description>", b"<description>api_key=mock ")
        with patch.object(automation, "_request", return_value=rss) as request, \
                self.assertRaises(briefing.CollectionError) as caught:
            briefing.collect(profile, DAY, [])
        request.assert_called_once_with(ROOF["url"])
        self.assertEqual(caught.exception.coverage["checked"], 1)
        self.assertNotIn("mock", str(caught.exception))
