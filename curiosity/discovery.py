"""Generate feeds and the sitemap from the same selected article set."""
from datetime import datetime, timezone
from email.utils import format_datetime
from html import escape
from xml.etree import ElementTree as ET

ATOM = "http://www.w3.org/2005/Atom"
SITEMAP = "http://www.sitemaps.org/schemas/sitemap/0.9"


def _node(root, name, value, **attrs):
    ET.SubElement(root, name, attrs).text = value


def _xml(root):
    ET.indent(root)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True) + b"\n"


def discovery_files(cfg, pages, entries):
    brand, base = cfg["brand"], cfg["publish"]["baseUrl"]
    sitemap = ET.Element("urlset", xmlns=SITEMAP)
    for path in sorted(pages):
        _node(ET.SubElement(sitemap, "url"), "loc", base + path)
    rss = ET.Element("rss", version="2.0")
    channel = ET.SubElement(rss, "channel")
    _node(channel, "title", brand["name"])
    _node(channel, "link", base)
    _node(channel, "description", escape(brand["description"]))
    atom = ET.Element("feed", xmlns=ATOM)
    _node(atom, "id", base)
    _node(atom, "title", brand["name"])
    _node(atom, "updated", pages[""] + "T00:00:00Z")
    _node(ET.SubElement(atom, "author"), "name", brand["byline"])
    ET.SubElement(atom, "link", rel="self", href=base + "atom.xml")
    ET.SubElement(atom, "link", rel="alternate", href=base)
    if cfg.get("language") == "en":
        _node(channel, "language", "en")
        atom.set("{http://www.w3.org/XML/1998/namespace}lang", "en")
    for path, row in entries:
        url = base + path
        item = ET.SubElement(channel, "item")
        _node(item, "title", row["title"])
        _node(item, "link", url)
        _node(item, "guid", url, isPermaLink="true")
        _node(item, "description", escape(row["summary"]))
        date = datetime.fromisoformat(row["issue"]).replace(tzinfo=timezone.utc)
        _node(item, "pubDate", format_datetime(date, usegmt=True))
        entry = ET.SubElement(atom, "entry")
        _node(entry, "id", url)
        ET.SubElement(entry, "link", href=url)
        _node(entry, "title", row["title"], type="text")
        _node(entry, "updated", row["issue"] + "T00:00:00Z")
        _node(entry, "summary", row["summary"], type="text")
    return {"rss.xml": _xml(rss), "atom.xml": _xml(atom), "sitemap.xml": _xml(sitemap)}
