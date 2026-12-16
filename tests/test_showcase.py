"""Public demo consistency, including nested Pages URLs and local source links."""
from html.parser import HTMLParser
from pathlib import Path
import posixpath
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

import showcase


BASE = "https://paper.example.org/demos/press/"


class Links(HTMLParser):
    def __init__(self, page):
        super().__init__()
        self.urls = []
        self.feedlinks = []
        self.feed(page)
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ("a", "img", "script") or (tag == "link" and attrs["rel"] == "stylesheet"):
            target = attrs.get("href") or attrs.get("src")
            if target:
                self.urls.append(target)
        if tag == "link" and attrs["rel"] == "alternate":
            self.feedlinks.append(attrs["href"])


class DemoTests(unittest.TestCase):
    def test_cli_isolated_output_and_rebuild(self):
        with TemporaryDirectory() as folder, patch("socket.socket", side_effect=AssertionError):
            output = Path(folder) / "public"
            self.assertEqual(showcase.main(["--base-url", BASE, "--output", str(output)]), 0)
            self.assertEqual(showcase.build(BASE.rstrip("/")), {
                file.relative_to(output).as_posix(): file.read_bytes()
                for file in output.rglob("*") if file.is_file()
            })
            desk = (showcase.ROOT / "desk.html").read_bytes()
            for page in ("index.html", "desk.html"):
                self.assertEqual((output / page).read_bytes(), desk)
            self.assertEqual({p.name for p in output.iterdir()}, {"index.html", "desk.html", "sample"})
            self.assertFalse(list(output.rglob("*.json")))

    def test_all_demo_pages_labeled_and_links_work_offline(self):
        pages = showcase.build(BASE)
        sources = set()
        for name, data in pages.items():
            if not name.startswith("sample/") or not name.endswith(".html"):
                continue
            page = data.decode()
            with self.subTest(name=name):
                self.assertIn("虚构样刊", page)
                self.assertIn("返回编辑台", page)
                self.assertIn('download="desk.html"', page)
                parser = Links(page)
                targets = set()
                for link in parser.urls:
                    self.assertFalse(urlsplit(link).scheme or link.startswith("/"), link)
                    path = posixpath.normpath(posixpath.join(posixpath.dirname(name), link))
                    self.assertIn(path, pages)
                    targets.add(path)
                self.assertIn("index.html", targets)
                self.assertIn("desk.html", targets)
                if not name.startswith("sample/sources/"):
                    self.assertEqual(parser.feedlinks, [BASE + "sample/rss.xml", BASE + "sample/atom.xml"])
                if name.startswith("sample/articles/"):
                    notes = [path for path in targets if path.startswith("sample/sources/") and path.count("/") == 4]
                    self.assertEqual(len(notes), 1)
                    sources.add(notes[0])
                    self.assertIn("回到报纸读推荐理由", pages[notes[0]].decode())
        self.assertEqual(len(sources), 6)

    def test_two_issues_and_public_feeds(self):
        pages = showcase.build(BASE)
        before = pages["sample/issues/2026-12-09/index.html"].decode()
        after = pages["sample/issues/2026-12-16/index.html"].decode()
        self.assertIn("下一期", before)
        self.assertIn("上一期", after)
        self.assertIn("搜索所有期次", pages["sample/archive/index.html"].decode())
        rss = ET.fromstring(pages["sample/rss.xml"])
        expected = {BASE + p.removesuffix("index.html") for p in pages if p.startswith("sample/articles/")}
        self.assertEqual({item.text for item in rss.findall("channel/item/link")}, expected)
        self.assertEqual(len(expected), 6)

    def test_malformed_base_rejected(self):
        for value in ("https://paper.example.org/../", "http://example.org/", "https://example.org/?key=x"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                showcase.build(value)
