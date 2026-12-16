"""Validate every public file and only write to a new or empty staging directory."""
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urljoin, urlsplit
import json
import posixpath
import xml.etree.ElementTree as ET

from .config import public_url
from .discovery import SITEMAP, ATOM


def fingerprint(files):
    entries = [name + " " + sha256(files[name]).hexdigest() + "\n" for name in sorted(files)]
    return sha256("".join(entries).encode()).hexdigest()


class _Page(HTMLParser):
    def __init__(self, reader=None):
        super().__init__()
        self.canonical, self.og, self.links, self.h1 = [], [], [], 0
        self.graph = []
        self.in_graph = False
        self.reader = reader
        self.scripts = 0

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        if tag == "link" and attr.get("rel") == "canonical":
            self.canonical.append(attr.get("href"))
        if tag == "meta" and attr.get("property") == "og:url":
            self.og.append(attr.get("content"))
        if tag == "script":
            if self.reader and attr == {"defer": None, "src": self.reader}:
                self.scripts += 1
                return
            if attr.get("type") != "application/ld+json" or "src" in attr:
                raise ValueError("unexpected executable script")
            self.in_graph = True
        if tag == "h1":
            self.h1 += 1
        if "href" in attr:
            self.links.append(attr["href"])

    def handle_endtag(self, tag):
        if tag == "script":
            self.in_graph = False

    def handle_data(self, data):
        if self.in_graph:
            self.graph.append(data)


def validate_files(files, cfg):
    base = cfg["publish"]["baseUrl"]
    urls = set()
    for name, data in files.items():
        if not name.endswith(".html"):
            continue
        script = posixpath.relpath("reader.js", posixpath.dirname(name) or ".")
        page = _Page(script if cfg.get("reader") else None)
        page.feed(data.decode())
        page.close()
        if cfg.get("reader") and (page.scripts != 1 or "reader.js" not in files):
            raise ValueError("missing reader enhancements")
        expected = base + name.removesuffix("index.html")
        graph = json.loads("".join(page.graph))
        if (page.canonical != [expected] or page.og != [expected] or page.h1 != 1
                or graph["url"] != expected or graph["isPartOf"]["name"] != cfg["brand"]["name"]):
            raise ValueError(f"inconsistent page metadata or heading: {name}")
        for ref in page.links:
            if urlsplit(ref).scheme:
                public_url(ref)
            else:
                target = posixpath.normpath(posixpath.join(posixpath.dirname(name), ref))
                if target not in files or urljoin(base + name, ref) != base + target:
                    raise ValueError(f"broken internal link: {name} -> {ref}")
        urls.add(expected)
    site_map = ET.fromstring(files["sitemap.xml"])
    loc = [e.text for e in site_map.iter("{" + SITEMAP + "}loc")]
    if set(loc) != urls or len(loc) != len(urls):
        raise ValueError("sitemap mismatch")
    articles = {u for u in urls if u.startswith(base + "articles/")}
    rss = ET.fromstring(files["rss.xml"]).findall("channel/item/link")
    atom = ET.fromstring(files["atom.xml"]).findall(f"{{{ATOM}}}entry/{{{ATOM}}}id")
    if not articles or any(len(t) != len(articles) or {e.text for e in t} != articles for t in (rss, atom)):
        raise ValueError("feed mismatch")


def compare_directory(output: Path, expected):
    if output.is_symlink() or not output.is_dir():
        raise ValueError("expected an existing output directory, not a symlink")
    names = set()
    for p in output.rglob("*"):
        if p.is_symlink():
            raise ValueError("unexpected symlink in output")
        if p.is_dir():
            continue
        name = p.relative_to(output).as_posix()
        if name not in expected or not p.is_file():
            raise ValueError(f"unexpected file: {name}")
        if p.stat().st_size != len(expected[name]) or p.read_bytes() != expected[name]:
            raise ValueError(f"changed file: {name}")
        names.add(name)
    if names != set(expected):
        raise ValueError(f"missing file: {min(set(expected) - names)}")


def write_site(output: Path, files):
    if output.is_symlink() or output.exists() and (not output.is_dir() or any(output.iterdir())):
        raise ValueError("choose a new or empty output folder; nothing was overwritten")
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent, prefix=".daily-") as folder:
        stage = Path(folder) / "edition"
        for name, data in files.items():
            target = stage / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        compare_directory(stage, files)
        if output.exists():
            output.rmdir()  # only succeeds if still empty
        stage.rename(output)
