"""Build a reader-owned newspaper from reviewed editions. All commands run offline."""
import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit

from .config import _text, _array, _shape, _unique, public_url
from .curate import text_key, url_key
from .extensions import validate_press
from .features import validate_features
from .i18n import language
from .render import render
from .site import fingerprint, validate_files, write_site
from .sources import _day

MAX_BYTES = 8 * 1024 * 1024


def decode(data):
    if len(data) > MAX_BYTES:
        raise ValueError("file exceeds 8 MiB")
    return json.loads(data.decode("utf-8-sig"), object_pairs_hook=_unique)


def read(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"expected regular file: {path.name}")
    with path.open("rb") as stream:
        return decode(stream.read(MAX_BYTES + 1))


def profile(paper, base=None):
    fields = "name byline description baseUrl style accent theme modules support"
    _shape(paper, fields + (" language" if isinstance(paper, dict) and "language" in paper else ""), "paper")
    brand = {k: _text(paper[k], k, 512 if k == "description" else 120)
             for k in ("name", "byline", "description")}
    for url in [paper["baseUrl"]] + ([base] if base is not None else []):
        public_url(url)
        if "?" in url or "#" in url or not re.fullmatch(r"(?:/[A-Za-z0-9_.-]+)*/?", urlsplit(url).path):
            raise ValueError("baseUrl requires a clean public path")
        if any(p in (".", "..") for p in urlsplit(url).path.split("/")):
            raise ValueError("relative path segments are not allowed")
    if paper["style"] not in ("paper", "mint", "night"):
        raise ValueError("choose paper, mint or night")
    if not re.fullmatch("#[0-9a-fA-F]{6}", _text(paper["accent"], "accent")):
        raise ValueError("accent must be #rrggbb")
    return dict(brand=brand, language=language(paper), publish=dict(baseUrl=url.rstrip("/") + "/"),
                theme=dict(style=paper["style"], accent=paper["accent"]),
                press=validate_press({k: paper[k] for k in ("theme", "modules", "support")}),
                reader=True)


def section_id(name):
    return "s-" + hashlib.sha256(name.encode()).hexdigest()[:16]


def compile_site(paper, editions, base=None):
    """Freeze article order and section membership. Never reselect previous issues."""
    cfg = profile(paper, base)
    issues, sections, seen = {}, {}, {}
    for edition in editions:
        _shape(edition, "date articles", "issue")
        day = _day(edition["date"])
        if day in issues:
            raise ValueError(f"duplicate issue: {day}")
        group = issues[day] = []
        for index, item in enumerate(_array(edition["articles"], "articles"), 1):
            if not isinstance(item, dict):
                raise ValueError(f"article {index} expects an object")
            fields = "title url date source sourceUrl section summary whyRead"
            _shape(item, fields + "".join(f" {k}" for k in ("note", "image") if k in item), f"article {index}")
            validate_features(item)
            for k, limit in (("title", 512), ("summary", 20000), ("whyRead", 4000),
                             ("source", 120), ("section", 120)):
                _text(item[k], k, limit)
            if _day(item["date"]) > day:
                raise ValueError(f"{day} #{index}: source date after issue date")
            if text_key(item["whyRead"]) in {text_key(item[k]) for k in ("summary", "title")}:
                raise ValueError(f"{day} #{index}: add an independent reason to read")
            public_url(item["sourceUrl"])
            key = url_key(public_url(item["url"]))
            if key in seen:
                raise ValueError(f"{day} #{index}: duplicate original, first used {seen[key]}")
            seen[key] = day
            section = item["section"].strip()
            slug = section_id(section)
            sections[slug] = section
            group.append(dict(item, reader=True, section=section, sourceName=item["source"], issue=day, interest=slug))
    cfg["interests"] = [dict(id=k, name=v) for k, v in sections.items()]
    files = render(cfg, issues)
    validate_files(files, cfg)
    return files


def from_packet(packet, base=None):
    _shape(packet, "paper issue", "press.json")
    return compile_site(packet["paper"], [packet["issue"]], base)


def archive(root):
    directory = root / "issues"
    if directory.is_symlink():
        raise ValueError("issues must not be a symlink")
    for path in sorted(directory.glob("*.json")):
        edition = read(path)
        if not isinstance(edition, dict) or edition.get("date") != path.stem:
            raise ValueError(f"expected issue date matching {path.name}")
        yield edition


def save(path, obj, *, replace=False):
    if path.is_symlink():
        raise ValueError("cannot write through a symlink")
    text = json.dumps(obj, ensure_ascii=False, indent=2) + "\n"
    if replace:
        with NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as tmp:
            tmp.write(text)
        os.replace(tmp.name, path)
    else:
        with path.open("x", encoding="utf-8") as stream:
            stream.write(text)


def ingest(root, packet):
    """An identical retry is safe. Never silently replace a dated issue."""
    _shape(packet, "paper issue", "press.json")
    issue = packet["issue"]
    _shape(issue, "date articles", "issue")
    day = _day(issue["date"])
    previous = list(archive(root))
    target = root / "issues" / (day + ".json")
    settings = root / "paper.json"
    if settings.is_symlink():
        raise ValueError("paper.json cannot be a symlink")
    if target.exists():
        if read(target) != issue:
            raise ValueError("date already archived; correct the dated file explicitly")
        if settings.exists():
            compile_site(read(settings), previous)
            return False
        compile_site(packet["paper"], previous)
    else:
        compile_site(packet["paper"], [*previous, issue])
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        save(target, issue)
    save(settings, packet["paper"], replace=True)
    return True


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, prog="python3 -m curiosity.press")
    commands = parser.add_subparsers(dest="action", required=True)
    desk = commands.add_parser("desk", help="local editor and full website preview")
    desk.add_argument("--port", type=int, default=8765)
    ingest_cmd = commands.add_parser("import", help="archive a reviewed press.json")
    ingest_cmd.add_argument("packet", type=Path)
    ingest_cmd.add_argument("--root", type=Path, required=True)
    build = commands.add_parser("build", help="validate and render a site")
    source = build.add_mutually_exclusive_group(required=True)
    source.add_argument("--input", type=Path, help="single press.json")
    source.add_argument("--root", type=Path, help="folder with paper.json and issues/")
    build.add_argument("--output", type=Path, required=True)
    build.add_argument("--base-url")
    args = parser.parse_args(argv)
    try:
        if args.action == "desk":
            from .preview import serve
            serve(args.port)
        elif args.action == "import":
            print("Archived." if ingest(args.root, read(args.packet)) else "Already archived.")
        else:
            if args.input:
                files = from_packet(read(args.input), args.base_url)
            else:
                files = compile_site(read(args.root / "paper.json"), archive(args.root), args.base_url)
            write_site(args.output, files)
            print(json.dumps(dict(files=len(files), sha256=fingerprint(files))))
    except (ValueError, OSError, RecursionError, OverflowError) as exc:
        print(f"{args.action} failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
