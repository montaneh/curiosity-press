"""Offline acceptance checks for presentation, CLI and data isolation."""
from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from curiosity.__main__ import main
from curiosity.config import load_config, validate
from curiosity.curate import load_candidates, select
from curiosity.render import render
from curiosity.site import validate_files, fingerprint, compare_directory, write_site


class SiteTests(unittest.TestCase):
    def setUp(self):
        self.path = ROOT / "examples/coast.json"
        self.cfg = load_config(self.path)
        self.rows = load_candidates(self.path.parent, self.cfg)
        self.issues, _ = select(self.cfg, self.rows)
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name) / "site"

    def command(self, *args, config=None, code=0):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err), patch("socket.socket", side_effect=AssertionError):
            status = main([*args, "--config", str(config or self.path)])
        self.assertEqual(status, code, err.getvalue())
        return json.loads(out.getvalue()) if code == 0 else err.getvalue()

    def test_real_plan_build_check_no_network(self):
        self.assertEqual(self.command("plan")["candidates"], 11)
        result = self.command("build", "--output", str(self.out))
        check = self.command("check", "--output", str(self.out))
        self.assertEqual(result["html"], 12)
        self.assertEqual(result["sha256"], check["sha256"])
        self.assertEqual(len(list(self.out.rglob("index.html"))), 12)
        self.assertEqual(len(ET.parse(self.out / "rss.xml").findall("channel/item")), 6)

    def test_prepare_feed_requires_review(self):
        data = self.command("prepare", "--source", "lamp", config=ROOT / "examples/sky.json")
        self.assertEqual(len(data), 1)
        self.assertFalse(data[0]["approved"])
        self.assertEqual(data[0]["whyRead"], "")
        self.command("prepare", "--source", "missing", code=1)

    def test_output_contains_only_selected_public_values(self):
        all_data = b"\n".join(render(self.cfg, self.issues).values()).decode()
        for row in self.rows:
            selected = any(row["url"] == x["url"] for group in self.issues.values() for x in group)
            self.assertEqual(row["url"] in all_data, selected)
        for value in ("station.json", "studio.json", "requireApproval", "minScore", "awaiting_approval"):
            self.assertNotIn(value, all_data)

    def test_brand_quotes_and_script_text_are_inert(self):
        text = '</script><script>alert("test")</script><img src=x>'
        self.cfg["brand"]["name"] = text
        row = self.issues[max(self.issues)][0]
        row["summary"] = text
        files = render(self.cfg, self.issues)
        validate_files(files, self.cfg)
        page = files["index.html"].decode()
        self.assertEqual(page.count("<script"), 1)
        self.assertIn("&lt;img", page)
        self.assertNotIn("<img", page)
        self.assertNotIn(text, files["rss.xml"].decode())

    def test_all_styles_nested_base_and_author(self):
        digests = set()
        for style in ("mint", "paper", "night"):
            cfg = deepcopy(self.cfg)
            cfg["theme"] = {"style": style, "accent": "#234abc"}
            cfg["brand"] = {"name": "New Journal", "byline": "A Group", "description": "A & B"}
            cfg["publish"]["baseUrl"] = "https://example.org/nested/edition"
            validate(cfg)
            files = render(cfg, self.issues)
            validate_files(files, cfg)
            page = files["index.html"].decode()
            self.assertIn(f'body class="{style}"', page)
            self.assertIn("https://example.org/nested/edition/", page)
            self.assertIn("A Group", page)
            self.assertNotIn("潮汐观察报", page)
            digests.add(fingerprint(files))
        self.assertEqual(len(digests), 3)

    def test_empty_selection_no_site(self):
        with self.assertRaises(ValueError):
            render(self.cfg, {})

    def test_missing_foreign_and_tampered_files_fail(self):
        files = render(self.cfg, self.issues)
        write_site(self.out, files)
        extra = self.out / "private-note"
        extra.write_text("private")
        with self.assertRaisesRegex(ValueError, "unexpected"):
            compare_directory(self.out, files)
        extra.unlink()
        page = self.out / "index.html"
        page.write_text("tampered")
        self.assertIn("changed file", self.command("check", "--output", str(self.out), code=1))
        page.unlink()
        with self.assertRaisesRegex(ValueError, "missing"):
            compare_directory(self.out, files)

    def test_never_overwrite_existing_output(self):
        self.out.mkdir()
        (self.out / "mine").write_text("unchanged")
        self.command("build", "--output", str(self.out), code=1)
        self.assertEqual((self.out / "mine").read_text(), "unchanged")
        self.assertEqual(len(list(self.out.iterdir())), 1)

    def test_validation_rejects_bad_url_or_feed_sets(self):
        for name, before, after in [
            ("index.html", b'archive/index.html', b'absent/index.html'),
            ("atom.xml", b'/articles/', b'/stale/'),
            ("rss.xml", b'/articles/', b'/stale/'),
            ("sitemap.xml", b'/coast/', b'/unrelated/')
        ]:
            with self.subTest(name=name):
                files = render(self.cfg, self.issues)
                files[name] = files[name].replace(before, after)
                with self.assertRaises(ValueError):
                    validate_files(files, self.cfg)


if __name__ == "__main__":
    unittest.main()
