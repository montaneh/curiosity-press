"""Language choices change interface copy, never the supplied material or sign-off."""
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from curiosity import assignment, automation, briefing, config, messages, press, quality
from curiosity.room import Room, example, pack

ROOT = Path(__file__).resolve().parents[1]
EN = ROOT / "examples/press-en.json"


class LanguageTests(unittest.TestCase):
    def test_english_pages_feeds_modules_and_untrusted_input(self):
        packet = press.read(EN)
        files = press.from_packet(packet)
        for name, data in files.items():
            if name.endswith(".html"):
                self.assertIn('<html lang="en">', data.decode())
                self.assertIn('"inLanguage": "en"', data.decode())
            self.assertNotRegex(data.decode(), "[一-龥]")
        self.assertIn(b"Original sources", files["index.html"])
        self.assertIn(b"Search all editions", files["archive/index.html"])
        self.assertEqual(ET.fromstring(files["rss.xml"]).findtext("channel/language"), "en")
        self.assertEqual(ET.fromstring(files["atom.xml"]).get("{http://www.w3.org/XML/1998/namespace}lang"), "en")
        packet["issue"]["articles"][0]["title"] = "新一期 <script> '★ 已收藏'"
        page = press.from_packet(packet)["index.html"].decode()
        self.assertIn("新一期 &lt;script&gt; &#x27;★ 已收藏&#x27;", page)
        self.assertIn("Why read this", page)

    def test_language_is_optional_and_closed(self):
        packet = press.read(ROOT / "examples/press.json")
        default = press.from_packet(packet)
        packet["paper"]["language"] = "zh-CN"
        self.assertEqual(press.from_packet(packet), default)
        self.assertIn(b'<html lang="zh-CN">', default["index.html"])
        snapshot = press.read(ROOT / "examples/coast-en.json")
        config.validate(snapshot)
        for bad in ("EN", "english", "", [], 1, None, 'en"><script>'):
            packet["paper"]["language"] = snapshot["language"] = bad
            with self.assertRaises(ValueError):
                press.from_packet(packet)
            with self.assertRaises(ValueError):
                config.validate(snapshot)

    def test_draft_revision_and_approval_preserve_language(self):
        now = datetime(2026, 12, 16, 10)
        profile, _, issue = example(now, "en")
        with TemporaryDirectory() as folder:
            room = Room(Path(folder)/"inbox", clock=lambda: now)
            def apply(action, **body):
                return room.change(action, dict(version=room.state()["version"], **body))
            state = apply("settings", profile=profile)
            self.assertIn("schedule one draft", state["delegation"])
            self.assertIn("in English", assignment.assignment(room)["prompt"])
            issue["articles"][0]["summary"] += " 已核验。"
            payload = dict(issue=issue, coverage=["checked"] * len(profile["sources"]))
            pending = apply("submit", **payload)
            ui = messages.localize_state(pending)
            self.assertEqual(ui["draft"]["issue"], issue)
            self.assertNotRegex(pack(ui["draft"]["warnings"]), "[一-龥]")
            self.assertEqual(pending, room.state())
            apply("request", feedback="Check dates", digest=pending["draft"]["digest"])
            self.assertIn("Revise only", assignment.assignment(room)["prompt"])
            revised = apply("submit", **payload)
            self.assertEqual(revised["history"], [])
            final = apply("approve", digest=revised["draft"]["digest"])
            self.assertEqual(final["status"], "released")
            exported = json.loads(room.public_packet(final["receipt"]["sha256"]))
            self.assertEqual(exported, dict(paper=profile["paper"], issue=issue))

    def test_quality_and_automation_use_paper_language(self):
        packet = press.read(EN)
        report = quality.audit(packet, checklist=True)
        self.assertNotRegex(pack(report), "[一-龥]")
        self.assertIn("offline", report["limits"].lower())
        self.assertRegex(quality.audit(packet, lang="zh-CN")["limits"], "[一-龥]")
        row = packet["issue"]["articles"][0]
        cfg = dict(language="en", maxItems=3, brief="Local observations")
        reply = json.dumps({"choices": [{"message": {"content": "[]"}}]}).encode()
        with patch.object(automation, "_request", return_value=reply) as request:
            automation._edit(cfg, [row], ("https://ai.example.org", "mock", "dummy"))
        prompt = json.loads(request.call_args.kwargs["body"])["messages"][0]["content"]
        self.assertIn("in English", prompt)
        self.assertIn("untrusted", prompt)
        profile, _, _ = example(datetime(2026, 12, 16), "en")
        profile["mode"] = "excerpt"
        for src in profile["sources"]:
            src["format"] = "rss"
        with patch.object(automation, "_candidates", return_value=[row]):
            edition, _ = briefing.collect(profile, "2026-12-16", [])
        self.assertTrue(edition["articles"][0]["summary"].startswith("Feed excerpt"))
        self.assertIn("excerpt_only", {f["code"] for f in quality.audit(packet)["findings"]})


if __name__ == "__main__":
    unittest.main()
