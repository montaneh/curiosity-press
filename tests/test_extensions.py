"""An extension changes presentation only. It cannot add articles or load code."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from curiosity.config import load_config
from curiosity.curate import load_candidates, select
from curiosity.extensions import validate_press
from curiosity.render import render
from curiosity.site import validate_files

ROOT = Path(__file__).resolve().parents[1]


class PresentationTests(unittest.TestCase):
    def setUp(self):
        self.cfg = load_config(ROOT / "examples/coast.json")
        self.rows = load_candidates(ROOT / "examples", self.cfg)
        self.issues, _ = select(self.cfg, self.rows)

    def build(self, **options):
        cfg = dict(self.cfg, press=validate_press(options))
        files = render(cfg, self.issues)
        validate_files(files, cfg)
        return files

    def test_default_is_optional(self):
        self.assertEqual(self.build(), self.build(theme="default", modules=[], support=None))

    def test_theme_never_changes_feed_or_page_set(self):
        plain = self.build()
        for css in (ROOT / "themes").glob("*.css"):
            with self.subTest(theme=css.stem):
                files = self.build(theme=css.stem)
                self.assertEqual(files.keys(), plain.keys())
                self.assertIn(css.read_bytes(), files["style.css"])
                for name in ("rss.xml", "atom.xml", "sitemap.xml"):
                    self.assertEqual(files[name], plain[name])

    def test_modules_render_selected_stories_once_per_issue(self):
        files = self.build(modules=["spotlight", "reading-list"])
        for name, day in [("index.html", max(self.issues)), ("issues/2026-12-15/index.html", min(self.issues))]:
            page = files[name].decode()
            self.assertEqual(page.count("module-spotlight"), 1)
            self.assertEqual(page.count("module-reading-list"), 1)
            index = page.split("module-reading-list")[1]
            self.assertEqual(index.count("<li>"), len(self.issues[day]))
            for row in self.rows:
                self.assertEqual(row["url"] in index, any(r["url"] == row["url"] for r in self.issues[day]))
        self.assertNotIn(b"module-", files["topics/shore/index.html"])
        self.assertNotIn(b"module-", files["archive/index.html"])

    def test_custom_module_escapes_filters_and_limits(self):
        with TemporaryDirectory() as temp, patch("curiosity.extensions._ROOT", Path(temp)):
            folder = Path(temp) / "modules"
            folder.mkdir()
            data = {"kind": "highlights", "title": "<Title>", "limit": 1, "section": "城市设计"}
            (folder / "custom.json").write_text(json.dumps(data), encoding="utf-8")
            city = next(r for r in self.issues[max(self.issues)] if r["interest"] == "city")
            city.update(title="<img src=x>", whyRead="<script>", sourceName="books & more")
            part = self.build(modules=["custom"])["index.html"].decode().split("module-custom")[1]
            for value in ("&lt;Title&gt;", "&lt;img src=x&gt;", "&lt;script&gt;", "books &amp; more"):
                self.assertIn(value, part)
            self.assertEqual(part.count("<li>"), 1)

    def test_support_link_is_local_to_pages(self):
        url = "https://support.example.org/press"
        files = self.build(support={"url": url, "label": "<Subscribe>"})
        for name, content in files.items():
            page = content.decode()
            self.assertEqual(url in page, name.endswith(".html"))
            if name.endswith(".html"):
                self.assertIn("&lt;Subscribe&gt;", page)
                self.assertIn('rel="sponsored noopener noreferrer"', page)

    def test_reject_unknown_or_unsafe_inputs(self):
        for options in (
            None, {"css": "a"}, {"theme": "../style"}, {"theme": []}, {"theme": "not-installed"},
            {"modules": [3]}, {"modules": "spotlight"}, {"modules": ["../x"]},
            {"modules": ["spotlight", "spotlight"]}, {"modules": ["a.py"]},
            {"support": {}}, {"support": {"label": " ", "url": "https://pay.example.org/"}},
            *({"support": {"label": "Pay", "url": url}} for url in (
                "http://pay.example.org/", "https://pay.example.org/?token=x",
                "https://a:b@pay.example.org/", "javascript:void(0)"))
        ):
            with self.subTest(options=options), self.assertRaises(ValueError):
                validate_press(options)

    def test_forbid_theme_symlink(self):
        with TemporaryDirectory() as temp, patch("curiosity.extensions._ROOT", Path(temp)):
            folder = Path(temp) / "themes"
            folder.mkdir()
            (folder / "link.css").symlink_to(ROOT / "themes/folio.css")
            with self.assertRaises(ValueError):
                self.build(theme="link")
