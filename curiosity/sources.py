"""Offline adapters for editorial JSON, RSS 2.0 and Atom 1.0 snapshots.

All paths are relative to the supplied configuration directory. Neither the
source's attribution URL nor any URL from a feed is requested during import.
"""

import json
import re
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from pathlib import Path, PureWindowsPath
from xml.etree import ElementTree as ET

from .config import public_url

_MAX_BYTES = 2 * 1024 * 1024
_MAX_ITEMS = 500
_FIELDS = {"title", "url", "date", "summary", "whyRead", "tags", "approved", "score"}
_BAD_TEXT = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\ud800-\udfff\ufffe\uffff]")
_ATOM = "{http://www.w3.org/2005/Atom}"
_DC = "{http://purl.org/dc/elements/1.1/}"


def _read(root, name):
    if (not isinstance(name, str) or not name.strip() or "\\" in name or ":" in name
            or PureWindowsPath(name).drive or Path(name).is_absolute()
            or any(part in ("", ".", "..") for part in name.split("/"))):
        raise ValueError("file must be a relative path without '..'")
    try:
        base = Path(root).resolve(strict=True)
        path = (base / name).resolve(strict=True)
        if not path.is_relative_to(base) or not path.is_file():
            raise ValueError("source must be a regular file inside the config directory")
        with path.open("rb") as stream:
            data = stream.read(_MAX_BYTES + 1)
    except (OSError, RuntimeError) as error:
        raise ValueError("cannot read source file") from error
    if len(data) > _MAX_BYTES:
        raise ValueError("source exceeds 2 MiB")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise ValueError("source must be UTF-8") from error


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON field")
        result[key] = value
    return result


def _text(value, field, limit, *, required=True):
    if (not isinstance(value, str) or len(value) > limit or _BAD_TEXT.search(value)
            or (required and not value.strip())):
        raise ValueError(f"invalid {field} (text, at most {limit} characters)")
    return value.strip()


def _day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("date must be YYYY-MM-DD")
    return date.fromisoformat(value).isoformat()


def _normalize(row):
    if not isinstance(row, dict) or row.keys() - _FIELDS:
        raise ValueError("expected an article object with known fields only")
    score, approved, tags = row.get("score", 50), row.get("approved", False), row.get("tags", [])
    if type(score) is not int or not 0 <= score <= 100:
        raise ValueError("score must be an integer from 0 to 100")
    if type(approved) is not bool:
        raise ValueError("approved must be a boolean")
    if not isinstance(tags, list) or len(tags) > 32:
        raise ValueError("tags must be a list of at most 32 strings")
    return {
        "title": _text(row.get("title"), "title", 512),
        "url": public_url(_text(row.get("url"), "url", 4096)),
        "date": _day(row.get("date")),
        "summary": _text(row.get("summary"), "summary", 20000),
        "whyRead": _text(row.get("whyRead", ""), "whyRead", 4000, required=False),
        "tags": [_text(tag, "tag", 128) for tag in tags],
        "approved": approved,
        "score": score,
    }


class _PlainText(HTMLParser):
    """Extract display text, not safe HTML. The renderer must still escape it."""

    hidden = {"script", "style", "template"}
    breaks = {"br", "p", "div", "li", "ul", "ol", "section", "article", "tr", "td"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.depth = 0

    def handle_starttag(self, tag, attrs):
        tag = tag.split(":")[-1]
        if tag in self.hidden:
            self.depth += 1
        if tag in self.breaks:
            self.parts.append(" ")

    def handle_endtag(self, tag):
        tag = tag.split(":")[-1]
        if tag in self.hidden and self.depth:
            self.depth -= 1
        if tag in self.breaks:
            self.parts.append(" ")

    def handle_data(self, data):
        if not self.depth:
            self.parts.append(data)


def _xhtml(node, parser):
    """Handle actual XHTML nodes without expanding shared namespace strings."""
    parser.handle_data(node.text or "")
    for child in node:
        tag = child.tag.rsplit("}", 1)[-1].lower()
        parser.handle_starttag(tag, {})
        _xhtml(child, parser)
        parser.handle_endtag(tag)
        parser.handle_data(child.tail or "")


def _plain(node):
    if node is None:
        return ""
    parser = _PlainText()
    try:
        if len(node):
            _xhtml(node, parser)
        else:
            parser.feed(node.text or "")
        parser.close()
    except (AssertionError, RecursionError) as error:
        raise ValueError("invalid markup in feed") from error
    return " ".join("".join(parser.parts).split())


def _feed_day(value):
    value = _text(value, "feed timestamp", 128)
    if len(value) == 10:
        return _day(value)
    try:
        try:
            iso = value[:-1] + "+00:00" if value.endswith("Z") else value
            stamp = datetime.fromisoformat(iso)
        except ValueError:
            stamp = parsedate_to_datetime(value)
        if stamp.tzinfo is None:
            raise ValueError("missing timezone")
        return stamp.astimezone(timezone.utc).date().isoformat()
    except (ValueError, TypeError, IndexError, OverflowError) as error:
        raise ValueError("invalid feed timestamp or missing timezone") from error


def _entry(node, atom, ns):
    if atom:
        link = next((el.get("href") for el in node.findall(ns + "link")
                     if el.get("rel", "alternate") == "alternate" and el.get("href")), None)
        summary = node.find(ns + "summary")
        if summary is None:
            summary = node.find(ns + "content")
        stamp = node.findtext(ns + "published") or node.findtext(ns + "updated")
        tags = [category.get("term") for category in node.findall(ns + "category")]
    else:
        link = node.findtext("link")
        summary = node.find("description")
        stamp = (node.findtext("pubDate") or node.findtext(_DC + "date")
                 or node.findtext("published") or node.findtext("updated") or node.findtext(_ATOM + "updated"))
        tags = [category.text for category in node.findall("category")]
    # A remote publisher can never pre-approve an item or set editorial scores.
    return {"title": _plain(node.find(ns + "title")), "url": link,
            "summary": _plain(summary), "date": _feed_day(stamp), "tags": tags}


class _BoundedTree(ET.TreeBuilder):
    """Limit structural complexity as elements arrive, even in ignored fields."""

    def __init__(self):
        super().__init__()
        self.count = self.depth = 0

    def start_ns(self, prefix, uri):
        if len(uri) > 1024:
            raise ValueError("excessive namespace length")

    def start(self, tag, attrs):
        self.count += 1
        self.depth += 1
        if self.depth > 64 or self.count > 25000 or len(attrs) > 128:
            raise ValueError("XML exceeds structure limits")
        return super().start(tag, attrs)

    def end(self, tag):
        self.depth -= 1
        return super().end(tag)


def _feed(content, atom):
    # Decode before checking declarations so alternate encodings cannot hide a DTD.
    if "\x00" in content or re.search(r"<!\s*(?:DOCTYPE|ENTITY)\b", content, re.I):
        raise ValueError("XML DTDs, entities and NUL bytes are forbidden")
    try:
        root = ET.fromstring(content, parser=ET.XMLParser(target=_BoundedTree()))
    except (ET.ParseError, LookupError, OverflowError) as error:
        raise ValueError("invalid feed XML") from error
    if atom and root.tag in {"feed", _ATOM + "feed"}:
        ns = _ATOM if root.tag.startswith(_ATOM) else ""
        return root.findall(ns + "entry"), ns
    if not atom and root.tag == "rss" and len(root.findall("channel")) == 1:
        return root.findall("channel/item"), ""
    raise ValueError("XML root does not match the selected feed format")


def load_source(root: Path, source: dict) -> list[dict]:
    """Fail the entire import if any entry is malformed. Return normalized rows."""
    if not isinstance(source, dict) or source.get("format") not in ("json", "rss", "atom"):
        raise ValueError("source format must be json, rss or atom")
    content = _read(root, source.get("file"))
    kind = source["format"]
    if kind == "json":
        try:
            rows = json.loads(content, object_pairs_hook=_unique_object)
        except RecursionError as error:
            raise ValueError("excessive JSON nesting") from error
        if not isinstance(rows, list):
            raise ValueError("JSON source must be an array")
    else:
        rows, ns = _feed(content, kind == "atom")
    if len(rows) > _MAX_ITEMS:
        raise ValueError(f"source exceeds {_MAX_ITEMS} items")
    result = []
    for position, row in enumerate(rows, start=1):
        try:
            if kind != "json":
                row = _entry(row, kind == "atom", ns)
            result.append(_normalize(row))
        except ValueError as error:
            raise ValueError(f"item {position}: {error}") from error
    return result
