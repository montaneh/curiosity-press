"""Load named presentation resources, never executable plugins from AI input."""
from html import escape
import json
from pathlib import Path
from urllib.parse import urlsplit

from .config import _integer, _shape, _SLUG, _text, _unique, public_url

_ROOT = Path(__file__).resolve().parent.parent


def _asset(folder, key, suffix):
    if not isinstance(key, str) or not _SLUG.fullmatch(key):
        raise ValueError(f"invalid {folder} ID")
    name = f"{key}.{suffix}"
    directory = _ROOT / folder
    path = directory / name
    if (directory.is_symlink() or path.is_symlink() or not path.is_file()
            or name not in (p.name for p in directory.iterdir())):
        raise ValueError(f"missing or unsafe resource: {folder}/{name}")
    return path.read_text(encoding="utf-8")


def _modules(keys):
    if not isinstance(keys, list) or len(keys) > 12:
        raise ValueError("press.modules expects up to 12 IDs")
    found = {}
    for key in keys:
        data = json.loads(_asset("modules", key, "json"), object_pairs_hook=_unique)
        if key in found:
            raise ValueError("duplicate module")
        if not isinstance(data, dict) or data.get("kind") not in ("cover", "links", "highlights"):
            raise ValueError(f"invalid module kind: {key}")
        if data["kind"] == "cover":
            _shape(data, "kind title", key)
            if any(module["kind"] == "cover" for module in found.values()):
                raise ValueError("choose only one cover")
        else:
            _shape(data, "kind title limit" + (" section" if "section" in data else ""), key)
            _integer(data["limit"], key + ".limit")
            if "section" in data:
                _text(data["section"], "section", 120)
        _text(data["title"], key + ".title", 80)
        found[key] = data
    return found


def prepare_press(options):
    """Validate and load all extensions once per build."""
    if not isinstance(options, dict) or options.keys() - {"theme", "modules", "support"}:
        raise ValueError("press accepts only theme, modules and support")
    support = options.get("support")
    if support is not None:
        _shape(support, "label url", "press.support")
        _text(support["label"], "support label", 60)
        if urlsplit(public_url(support["url"])).scheme != "https":
            raise ValueError("support link requires HTTPS")
    theme = options.get("theme", "default")
    css = _asset("themes", theme, "css") if theme != "default" else ""
    modules = _modules(options.get("modules", []))
    if modules or support:
        css = Path(__file__).with_name("extensions.css").read_text(encoding="utf-8") + css
    return modules, css.encode()


def validate_press(options):
    prepare_press(options)
    return options


def support_link(support):
    """A disclosed outbound link. No trackers, checkout widget or embedded HTML."""
    if not support:
        return ""
    return (f'<a class="support" href="{escape(support["url"])}" rel="sponsored noopener noreferrer">'
            f'{escape(support["label"])} ↗</a>')


def folio_plate():
    """Original woodcut-style relief. Keep each layer a single SVG path."""
    # Two plates, colored by the paper palette, overlap at the horizon.
    sea = "".join(
        f"M{x} {y} h{width}"
        for y in range(75, 121, 3)
        for x, width in ((0, 88 + y % 9 * 4), (140 + y % 7 * 4, 186))
    )
    surf = "".join(
        f"M0 {79+i} C45 {96+i} 80 {68+i} 152 {90+i} S268 {70+i} 360 {84+i}"
        for i in range(0, 54, 4)
    )
    hills = "".join(
        f"M122 {73+i} Q166 {68+i} 200 {45+i} T267 {36+i} T360 {3+i}"
        for i in range(0, 68, 3)
    )
    return (
        '<svg aria-hidden="true" viewBox="0 0 360 119" fill="none" stroke="currentColor">'
        '<circle cx="111" cy="43" r="28" stroke="none"/>'
        '<path stroke-width="1.4" d="M22 44q6-2 10 2q3-6 10-7 M56 22q8 0 12 5q4-7 10-7'
        ' M44 33q6-1 8 2q3-5 8-6"/>'
        f'<path stroke-width="1.32" d="{hills}"/>'
        '<path d="M0 72H360V120H0Z" fill="var(--paper)"/>'
        f'<path stroke-width=".9" d="{sea}"/>'
        '<path d="M0 79 C45 96 80 68 152 90 S268 70 360 84 V120 H0Z" fill="var(--paper)"/>'
        f'<path stroke-width="2" d="{surf}"/></svg>'
    )


def _guide(groups, link, article_path, key, title, t):
    """Give long editions a compact, keyboard-accessible index in editorial order."""
    columns = []
    for (_, section), group in groups.items():
        pick = group[1] if not columns and len(group) > 1 else group[0]
        thumbnail = pick.get("image", {}).get("url")
        titles = "".join(f'<li>{link(article_path(item), item["title"])}</li>' for item in group)
        columns.append(
            f'<div><details><summary>{escape(section)}<small>{t.count(len(group))}</small></summary>'
            f'<ol>{titles}</ol></details>'
            f'{link(article_path(pick), pick["title"], thumbnail=thumbnail)}</div>'
        )
    return (f'<section class="issue-guide module-{key}"><div class="guide-heading"><h2>{title}</h2>'
            f'<span>{t("点栏目名展开本期篇目", "Select a section to see all its stories")}</span></div>{"".join(columns)}</section>')


def issue_modules(modules, rows, link, article_path, t):
    """Return a section index and any supplemental blocks for just this issue."""
    cover, guide, blocks = "", "", []
    for key, module in modules.items():
        title = escape(module["title"])
        if t.english:
            title = {("spotlight", "本期焦点"): "Section guide",
                     ("reading-list", "原文清单"): "Original sources"}.get((key, title), title)
        if module["kind"] == "cover":
            sections = {}
            for row in rows:
                pair = row["interest"], row["section"]
                sections.setdefault(pair, []).append(row)
            if len(rows) >= 12 and len(sections) > 1 and rows[0].get("reader"):
                sources = {row["sourceUrl"] for row in rows}
                stats = t(f"{len(sections)} 个栏目　·　{len(sources)} 个来源",
                          f"{len(sections)} sections · {len(sources)} " + ("source" if len(sources) == 1 else "sources"))
                cover = f'<div class="cover issue-stats">{stats}</div>'
                guide = _guide(sections, link, article_path, key, title, t)
                continue
            index = "".join(
                f'<li>{link("topics/" + slug + "/", name)}<small>{len(group):02}</small></li>'
                for (slug, name), group in sections.items()
            )
            cover = f'<section class="cover module-{key}"><h2>{title}</h2><ul>{index}</ul></section>'
            continue
        items = []
        for row in rows:
            if "section" in module and row["section"] != module["section"]:
                continue
            excerpt = ""
            if module["kind"] == "highlights":
                if not row["whyRead"]:
                    continue
                excerpt = f'<p>{escape(row["whyRead"])}</p>'
            items.append(
                f'<li><a href="{escape(row["url"])}" rel="noreferrer noopener">'
                f'<span>{escape(row["title"])}</span><small>{escape(row["sourceName"])} ↗</small>'
                f'</a>{excerpt}</li>')
            if len(items) == module["limit"]:
                break
        if items:
            blocks.append(f'<section class="collection module-{key}">'
                          f'<h2>{title}</h2><ol>{"".join(items)}</ol></section>')
    return cover, guide, "".join(blocks)
