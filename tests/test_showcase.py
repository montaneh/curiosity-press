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
from curiosity import press, quality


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
        sources = {"sample/": set(), "sample/en/": set()}
        for name, data in pages.items():
            if not name.startswith("sample/") or not name.endswith(".html"):
                continue
            page = data.decode()
            with self.subTest(name=name):
                en = name.startswith("sample/en/")
                folder = "sample/en/" if en else "sample/"
                self.assertIn('lang="en"' if en else 'lang="zh-CN"', page)
                self.assertIn("Fictional sample" if en else "虚构样刊", page)
                self.assertIn("Open editor" if en else "返回编辑台", page)
                if en:
                    self.assertNotRegex(page.replace("中文", ""), "[一-龥]")
                self.assertIn('download="desk.html"', page)
                parser = Links(page)
                targets = set()
                for link in parser.urls:
                    self.assertFalse(urlsplit(link).scheme or link.startswith("/"), link)
                    path = posixpath.normpath(posixpath.join(posixpath.dirname(name), urlsplit(link).path))
                    self.assertIn(path, pages)
                    targets.add(path)
                self.assertIn("index.html", targets)
                self.assertIn("desk.html", targets)
                if not name.startswith(folder + "sources/"):
                    self.assertEqual(parser.feedlinks, [BASE + folder + "rss.xml", BASE + folder + "atom.xml"])
                if name.startswith(folder + "articles/"):
                    notes = [path for path in targets if path.startswith(folder + "sources/") and path.count("/") == 4 + en]
                    self.assertEqual(len(notes), 1)
                    sources[folder].add(notes[0])
                    self.assertIn("Back to the editor" if en else "回到报纸读推荐理由", pages[notes[0]].decode())
        self.assertEqual([len(s) for s in sources.values()], [59, 59])

    def test_four_issues_and_public_feeds(self):
        pages = showcase.build(BASE)
        before = pages["sample/issues/2026-12-09/index.html"].decode()
        after = pages["sample/issues/2026-12-16/index.html"].decode()
        self.assertIn("下一期", before)
        self.assertIn("上一期", after)
        self.assertIn("搜索所有期次", pages["sample/archive/index.html"].decode())
        rss = ET.fromstring(pages["sample/rss.xml"])
        expected = {BASE + p.removesuffix("index.html") for p in pages if p.startswith("sample/articles/")}
        self.assertEqual({item.text for item in rss.findall("channel/item/link")}, expected)
        self.assertEqual(len(expected), 59)
        archive = pages["sample/archive/index.html"].decode()
        self.assertEqual(archive.count('class="edition"'), 4)
        self.assertEqual(archive.count('class="result"'), 59)
        for date, count in [("09", 3), ("14", 8), ("15", 8), ("16", 40)]:
            html = pages[f"sample/issues/2026-12-{date}/index.html"].decode()
            self.assertEqual(html.count("<article "), count)
            self.assertEqual('class="issue-guide ' in html, count == 40)

    def test_full_edition_has_distinct_sections_and_local_art(self):
        pages = showcase.build(BASE)
        home = pages["sample/index.html"].decode()
        self.assertIn("8 个栏目　·　19 个来源", home)
        self.assertIn("img-src 'self';", home)
        self.assertNotIn(".example.org/", home.replace(BASE, ""))
        self.assertEqual(home.count('<details class="annotation"'), 15)
        guide = home.split('<section class="issue-guide ')[1].split("</section>")[0]
        self.assertEqual(guide.count("<small>5 篇</small>"), 8)
        self.assertEqual(guide.count("<li>"), 40)
        self.assertNotIn("art/ferry.svg", guide)
        self.assertIn("art/ice-bell.svg", guide)
        art = [data for path, data in pages.items() if path.startswith("sample/art/")]
        self.assertEqual(len(art), 9)
        for data in art:
            svg = ET.fromstring(data)
            self.assertEqual(svg.get("viewBox"), "0 0 800 520")
            for element in svg.iter():
                self.assertIn(element.tag.split("}")[-1], {
                    "svg", "title", "defs", "g", "path", "rect", "circle", "ellipse", "pattern", "use"})
                for name, value in element.attrib.items():
                    self.assertFalse(name.lower().startswith("on"))
                    if name.endswith("href"):
                        self.assertTrue(value.startswith("#"))

    def test_sample_editions_pass_editorial_checks_in_order(self):
        for folder in [showcase.SAMPLE, showcase.SAMPLE / "en"]:
            self.check_editions(folder)

    def check_editions(self, folder):
        paper = press.read(folder / "paper.json")
        history = []
        for issue in press.archive(folder):
            report = quality.audit(dict(paper=paper, issue=issue), history)
            self.assertEqual(report["errors"], 0)
            self.assertTrue(all(f["code"] in {"example_url", "claim_scope"} for f in report["findings"]))
            history.append(issue)

    def test_demo_refuses_unmatched_urls_and_external_art(self):
        for field in ("url", "sourceUrl", "image"):
            edition = list(press.archive(showcase.SAMPLE))[-1]
            item = edition["articles"][0]
            if field == "image":
                item[field]["url"] = "https://images.example.net/cover.svg"
            else:
                item[field] = "https://other.example.com/ferry"
            with self.subTest(field=field), patch.object(press, "archive", return_value=[edition]):
                with self.assertRaisesRegex(ValueError, "fictional source|local illustration"):
                    showcase.build(BASE)

    def test_malformed_base_rejected(self):
        for value in ("https://paper.example.org/../", "http://example.org/", "https://example.org/?key=x"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                showcase.build(value)
