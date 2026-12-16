"""Local, fully synthetic input fixtures. No downloads or external services."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from curiosity.sources import load_source


ROW = {"title": "Rain atlas", "date": "2026-04-02", "url": "https://demo.example/rain",
       "summary": "An imaginary survey of raindrops."}
RSS = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><item>
<title>Rain &amp; clouds</title><link>https://demo.example/weather</link>
<description><![CDATA[<p>Blue <b>sky</b>.</p><p>More &amp; more.</p><script>hidden</script>]]></description>
<pubDate>Thu, 02 Apr 2026 00:15:00 +0800</pubDate>
<category>Clouds</category><category>Rain</category>
<approved>true</approved><score>100</score>
</item></channel></rss>"""
ATOM = """<feed xmlns="http://www.w3.org/2005/Atom"><entry>
<title>风向</title><link href="https://demo.example/index" rel="self"/>
<link rel="alternate" href="https://demo.example/wind"/>
<summary type="html">&lt;em&gt;云层&lt;/em&gt;在移动。</summary>
<published>2026-04-02T23:30:00-04:00</published><updated>2026-04-04T12:03:00Z</updated>
<category term="Weather"/></entry></feed>"""


class SourceTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "input"
        self.root.mkdir()
        self.source = {"id": "demo", "name": "Demo", "format": "json",
                       "file": "items.json", "url": "https://demo.example/"}

    def read(self, body, kind="json"):
        if not isinstance(body, bytes):
            body = body.encode("utf-8")
        (self.root / "items.json").write_bytes(body)
        return load_source(self.root, {**self.source, "format": kind})

    def test_json_fields_and_defaults(self):
        custom = dict(ROW, tags=["Rain"], whyRead="Compare shapes.", score=95, approved=True)
        with patch("socket.socket", side_effect=AssertionError("network access")):
            result = self.read("\ufeff" + json.dumps([ROW, custom]))
        expected = dict(ROW, score=50, approved=False, tags=[], whyRead="")
        self.assertEqual(result, [expected, custom])
        self.assertEqual(self.read("[]"), [])

    def test_reject_bad_row_instead_of_partial_import(self):
        bad_fields = [
            {"title": "  "}, {"summary": None}, {"date": "2026-02-29"}, {"date": "20260402"},
            {"date": "2026-04-02T00:00:00Z"}, {"url": "javascript:void(0)"}, {"url": "/relative"},
            {"url": "https://name@demo.example/"}, {"url": "https://demo.example/?api_key=fake"},
            {"score": True}, {"score": 2.0},
            {"score": -1}, {"score": 101}, {"approved": 1}, {"approved": "true"},
            {"whyRead": []}, {"tags": "rain"}, {"tags": [4]}, {"tags": [" "]},
            {"title": "X" * 513}, {"summary": "X" * 20001}, {"whyRead": "X" * 4001},
            {"tags": ["X" * 129]}, {"tags": ["X"] * 33}, {"title": "bad\x00title"},
            {"title": "\ud800"}, {"unrecognized": 1},
        ]
        for index, fields in enumerate(bad_fields):
            with self.subTest(case=index), self.assertRaisesRegex(ValueError, "item 2"):
                self.read(json.dumps([ROW, dict(ROW, **fields)]))

    def test_reject_malformed_or_oversized_input(self):
        duplicate = "[" + json.dumps(ROW)[:-1] + ', "title": "Repeated"}]'
        for body in [duplicate, "{}", "[", "[null]", "[{}]", b"\xff", " " * (2097152 + 1),
                     json.dumps([ROW] * 501), "[" * 5000 + "]" * 5000]:
            with self.subTest(length=len(body)), self.assertRaises(ValueError):
                self.read(body)
        with self.assertRaises(ValueError):
            self.read("[]", "yaml")

    def test_only_read_regular_files_inside_root(self):
        outside = self.root.parent / "out.json"
        outside.write_text("[]", encoding="utf-8")
        for path in ["../out.json", "a/../../out.json", str(outside), "C:\\example.json",
                     "file:///etc/passwd", "missing.json", "", ".", None, "a\0b"]:
            with self.subTest(path=path), self.assertRaises(ValueError):
                load_source(self.root, dict(self.source, file=path))
        nested = self.root / "cache"
        nested.mkdir()
        (nested / "snap.json").write_text("[]", encoding="utf-8")
        self.assertEqual(load_source(self.root, dict(self.source, file="cache/snap.json")), [])

    def test_symlink_escape(self):
        outside = self.root.parent / "out.json"
        outside.write_text("[]", encoding="utf-8")
        try:
            (self.root / "items.json").symlink_to(outside)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks unavailable")
        with self.assertRaises(ValueError):
            load_source(self.root, self.source)

    def test_rss_plain_text_unapproved_and_utc(self):
        with patch("socket.socket", side_effect=AssertionError("network access")):
            self.assertEqual(self.read(RSS, "rss"), [
                {"title": "Rain & clouds", "summary": "Blue sky. More & more.",
                 "date": "2026-04-01", "url": "https://demo.example/weather",
                 "tags": ["Clouds", "Rain"], "score": 50, "approved": False, "whyRead": ""}
            ])

    def test_atom_published_precedes_updated(self):
        self.assertEqual(self.read(ATOM, "atom"), [
            {"title": "风向", "url": "https://demo.example/wind", "date": "2026-04-03",
             "summary": "云层在移动。", "tags": ["Weather"], "approved": False,
             "score": 50, "whyRead": ""}
        ])

    def test_rss_dc_and_iso_date_only(self):
        fixture = """<rss xmlns:dc="http://purl.org/dc/elements/1.1/"><channel><item>
        <title>Leaves</title><description>Colors</description><link>https://demo.example/leaves</link>
        <dc:date>2026-04-05</dc:date></item></channel></rss>"""
        item, = self.read(fixture, "rss")
        self.assertEqual(item["date"], "2026-04-05")

    def test_atom_content_and_updated_fallback(self):
        fixture = """<feed><entry><title>Wind</title><updated>2026-04-04T12:03:00Z</updated>
        <link href="https://demo.example/wind"/><content type="xhtml">
        <div xmlns="http://www.w3.org/1999/xhtml"><p>Wind</p><style>hidden</style><p>patterns</p></div>
        </content></entry></feed>"""
        item, = self.read(fixture, "atom")
        self.assertEqual(item["date"], "2026-04-04")
        self.assertEqual(item["summary"], "Wind patterns")

    def test_bad_feed_structure_and_content(self):
        for kind, body in [
            ("rss", ATOM), ("atom", RSS), ("rss", "<rss/>"), ("atom", "<feed>"),
            ("rss", RSS.replace("https://demo.example/weather", "file:///etc/example")),
            ("rss", RSS.replace("Thu, 02 Apr 2026 00:15:00 +0800", "not a date")),
            ("rss", RSS.replace(" +0800", "")),
            ("atom", ATOM.replace("rel=\"alternate\"", "rel=\"related\"")),
            ("atom", ATOM.replace("&lt;em&gt;云层&lt;/em&gt;在移动。", " ")),
            ("atom", "<feed>" + "<x>" * 65 + "</x>" * 65 + "</feed>"),
            ("atom", "<feed>" + "<x/>" * 25001 + "</feed>"),
            ("atom", '<feed xmlns:q="' + "x" * 1025 + '"/>'),
            ("atom", "<feed " + " ".join(f'q{k}="t"' for k in range(129)) + "/>"),
        ]:
            with self.subTest(kind=kind, length=len(body)), self.assertRaises(ValueError):
                self.read(body, kind)

    def test_no_dtd_or_entities(self):
        for declaration in ['<!DOCTYPE feed>', '<!DOCTYPE feed [<!ENTITY x "text">]>',
                            '<!DOCTYPE feed SYSTEM "https://demo.example/test.dtd">']:
            body = declaration + "<feed/>"
            for encoding in ("utf-8", "utf-16", "utf-16le", "utf-32be"):
                with self.subTest(encoding=encoding), self.assertRaises(ValueError):
                    self.read(body.encode(encoding), "atom")
