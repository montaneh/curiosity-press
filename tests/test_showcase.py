"""Public demo consistency, including nested Pages URLs and local source links."""
from html.parser import HTMLParser
import json
from pathlib import Path
import posixpath
import re
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import urljoin, urlsplit
import xml.etree.ElementTree as ET

import showcase
from curiosity import press, quality


BASE = "https://paper.example.org/demos/press/"
UPSTREAM = "https://montaneh.github.io/curiosity-press/"
KEY_FILE = re.compile(r"[0-9a-fA-F]{32}\.txt")
AUTHOR_NAMES = ("黄梦婷", "Montane", "Montane Huang", "Montane Hwang")
# Match a full signature before the shorter "Montane" alias.
SIGNATURE = re.compile(r"(?:黄?梦婷)?Montane(?: Huang| Hwang)?|黄?梦婷")
SNIPPET_NAME = re.compile(r"梦婷|montane", re.IGNORECASE)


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


class ProjectPage(HTMLParser):
    """Read the public HTML before the editor's inline JavaScript runs."""

    SNIPPET_CONTAINERS = ("span", "div", "section")

    def __init__(self, data):
        super().__init__()
        self.meta = {}
        self.canonical = []
        self.languages = {}
        self.links = []
        self.schema = []
        self.text = []
        self.snippet_text = []
        self.nosnippet = []
        self.title = ""
        self.mode = None
        self.feed(data.decode())
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "html":
            self.lang = attrs.get("lang")
        elif tag in self.SNIPPET_CONTAINERS:
            self.nosnippet.append("data-nosnippet" in attrs)
        elif tag == "meta":
            key = attrs.get("name") or attrs.get("property")
            if key:
                self.meta.setdefault(key, []).append(attrs["content"])
        elif tag == "link":
            if attrs.get("rel") == "canonical":
                self.canonical.append(attrs["href"])
            elif attrs.get("rel") == "alternate" and "hreflang" in attrs:
                self.languages[attrs["hreflang"]] = attrs["href"]
        elif tag == "a" and "href" in attrs:
            self.links.append(attrs["href"])
        elif tag in ("script", "style", "title"):
            self.mode = "schema" if attrs.get("type") == "application/ld+json" else tag

    def handle_endtag(self, tag):
        if tag in ("script", "style", "title"):
            self.mode = None
        elif tag in self.SNIPPET_CONTAINERS:
            self.nosnippet.pop()

    def handle_data(self, data):
        if self.mode == "schema":
            self.schema.append(json.loads(data))
        elif self.mode == "title":
            self.title += data
        elif self.mode is None:
            self.text.append(data)
            if not any(self.nosnippet):
                self.snippet_text.append(data)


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
            self.assertEqual((output / "desk.html").read_bytes(), desk)
            self.assertIn("noindex", " ".join(ProjectPage(desk).meta["robots"]))
            for name in AUTHOR_NAMES:
                self.assertFalse(name.encode() in desk, name)
            self.assertEqual({p.name for p in output.iterdir()}, {
                "index.html", "desk.html", "sample", "en", "zh", "montane", "previews", "sitemap.xml",
            })
            self.assertFalse(list(output.rglob("*.json")))

    def test_searchable_project_and_static_language_pages(self):
        files = showcase.build(BASE)
        expected = {"zh-CN": BASE + "zh/", "en": BASE + "en/"}
        sitemap = ET.fromstring(files["sitemap.xml"])
        locations = sitemap.findall("{http://www.sitemaps.org/schemas/sitemap/0.9}url/"
                                    "{http://www.sitemaps.org/schemas/sitemap/0.9}loc")
        profile = BASE + "montane/"
        self.assertCountEqual([loc.text for loc in locations], [BASE, *expected.values(), profile])
        self.assertIn(b'id="switchLanguage"', files["index.html"])
        self.assertIn(b'id="brief"', files["index.html"])
        for folder in ("", "zh/", "en/", "montane/"):
            with self.subTest(folder=folder):
                # The editor contains one intro per language and shows only the active one.
                author = "梦婷Montane" if folder in ("", "zh/") else "Montane Huang"
                names = [author] if folder else [author, "Montane Huang"]
                page = ProjectPage(files[folder + "index.html"])
                address = BASE + folder
                links = [urljoin(address, href) for href in page.links]
                if address != profile:
                    self.assertEqual(links.count(profile), len(names))
                if address in (BASE, profile):
                    self.assertTrue(set(expected.values()).issubset(links))
                self.assertEqual(page.canonical, [address])
                self.assertEqual(page.meta["og:url"], [address])
                self.assertEqual(page.meta["author"], [author])
                self.assertNotIn("noindex", " ".join(page.meta.get("robots", [])))
                self.assertNotIn("google-site-verification", page.meta)
                body = " ".join("".join(page.text).split())
                self.assertIn("Curiosity Press", body)
                self.assertEqual(SIGNATURE.findall(body), names)
                snippet = "".join(page.snippet_text)
                self.assertIn("Curiosity Press", snippet)
                self.assertNotRegex(snippet, SNIPPET_NAME)
                self.assertTrue(page.title.strip())
                self.assertNotRegex(page.title, SNIPPET_NAME)
                for key in ("og:title", "description", "og:description"):
                    self.assertEqual(len(page.meta[key]), 1)
                    self.assertTrue(page.meta[key][0].strip())
                    self.assertNotRegex(page.meta[key][0], SNIPPET_NAME)
                if address == profile:
                    self.assertFalse(page.languages)
                    self.assertRegex(body, r"[一-龥]{3,}")
                    self.assertRegex(body, r"(?:[A-Za-z]+ ){4}")
                elif folder:
                    self.assertEqual(expected[page.lang], address)
                    self.assertRegex(body, r"[一-龥]{3,}" if folder == "zh/" else r"(?:[A-Za-z]+ ){4}")
                    self.assertEqual({k: page.languages[k] for k in expected}, expected)
                    self.assertIn(page.languages["x-default"], [BASE, *expected.values()])

    def test_readme_has_one_creator_link(self):
        readme = (showcase.ROOT / "README.md").read_text(encoding="utf-8")
        self.assertEqual(SIGNATURE.findall(readme), ["Montane Huang"])
        self.assertIn(f"[Montane Huang]({UPSTREAM}montane/)", readme)

    def test_project_pages_reference_one_shared_author_profile(self):
        files = showcase.build(BASE)
        profile = BASE + "montane/"
        person_ref = {"@id": profile + "#person"}
        for folder in ("", "zh/", "en/", "montane/"):
            with self.subTest(folder=folder):
                page = ProjectPage(files[folder + "index.html"])
                graph = [node for block in page.schema for node in block["@graph"]]
                for node in graph:
                    if "description" in node:
                        self.assertNotRegex(node["description"], SNIPPET_NAME)
                people = [node for node in graph if node["@type"] == "Person"]
                self.assertEqual(len(people), 1)
                person = people[0]
                self.assertEqual(person["@id"], person_ref["@id"])
                self.assertEqual(person["url"], profile)
                self.assertEqual(person["name"], "Montane Huang")
                aliases = {"黄梦婷", "Montane", "Montane Hwang", "montaneh"}
                self.assertTrue(aliases.issubset(person["alternateName"]))
                self.assertIsInstance(person["sameAs"], list)
                self.assertIn("https://github.com/montaneh", person["sameAs"])
                software = [n for n in graph if n["@type"] == "SoftwareSourceCode"]
                self.assertEqual([n["author"] for n in software], [person_ref])
                author_page = folder == "montane/"
                page_type = "ProfilePage" if author_page else "WebPage"
                main = person_ref if author_page else {"@id": software[0]["@id"]}
                self.assertEqual([n["mainEntity"] for n in graph if n["@type"] == page_type], [main])

    def test_verification_files_are_scoped_to_upstream_project(self):
        public = showcase.build(UPSTREAM)
        verification = ProjectPage(public["index.html"]).meta["google-site-verification"]
        self.assertEqual(len(verification), 1)
        self.assertTrue(verification[0].strip())
        keys = [name for name in public if KEY_FILE.fullmatch(name)]
        self.assertEqual(len(keys), 1)
        self.assertEqual(public[keys[0]].decode().strip(), keys[0].removesuffix(".txt"))
        for base in (BASE, UPSTREAM + "other/", "https://paper.example.org/curiosity-press/"):
            with self.subTest(base=base):
                other = showcase.build(base)
                self.assertFalse(any(KEY_FILE.fullmatch(name) for name in other))
                self.assertFalse(any(b"google-site-verification" in data
                                     for name, data in other.items() if name.endswith(".html")))

    def test_project_discovery_does_not_change_a_reader_owned_newspaper(self):
        packet = press.read(showcase.ROOT / "examples/press-en.json")
        files = press.from_packet(packet, BASE)
        self.assertFalse(any(name.startswith(("sample/", "previews/", "montane/")) or KEY_FILE.fullmatch(name)
                             for name in files))
        self.assertFalse(any(b"google-site-verification" in data for data in files.values()))
        for name in AUTHOR_NAMES:
            self.assertFalse(any(name.encode() in data for data in files.values()), name)
        reader = ProjectPage(files["index.html"])
        self.assertEqual(reader.canonical, [BASE])
        self.assertNotIn("noindex", " ".join(reader.meta.get("robots", [])))
        self.assertNotIn(UPSTREAM.encode(), files["sitemap.xml"])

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
                self.assertIn('<meta name="robots" content="noindex">', page)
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
