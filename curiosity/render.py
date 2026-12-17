"""Render static pages. Internal links also work when opening index.html locally."""
import hashlib
import json
import posixpath
from html import escape as esc
from pathlib import Path
from urllib.parse import urlsplit

from .features import features
from .i18n import Copy, language
from .curate import url_key
from .discovery import discovery_files
from .extensions import prepare_press, issue_modules, support_link, folio_plate


def article_path(row):
    key = hashlib.sha256(url_key(row["url"]).encode()).hexdigest()[:20]
    return f"articles/{key}/"


def _links(path):
    def link(target, label, active=False, thumbnail=None):
        href = posixpath.relpath(target + "index.html", path or ".")
        current = ' aria-current="page"' if active and path == target else ""
        image = (f'<img alt="" loading="lazy" referrerpolicy="no-referrer" src="{esc(thumbnail)}">'
                 if thumbnail else "")
        return f'<a href="{esc(href)}"{current}>{image}{esc(label)}</a>'
    return link


def _external(url, label):
    return f'<a class="source" href="{esc(url)}" rel="noreferrer noopener">{esc(label)}</a>'


def _drawing():
    curves = "".join(
        f'<path d="M0 {76+i*2} C75 {76-i*3} 88 {24+i*5} 151 {42+i*3} S244 {78-i*3} 300 {4+i*6}"/>'
        for i in range(17)
    )
    return ('<svg aria-hidden="true" viewBox="0 0 300 115" fill="none" stroke="currentColor" '
            'stroke-width="1.25"><circle cx="96" cy="24" r="19" fill="currentColor"/>'
            + curves + '</svg>')


def _accent(layout):
    """Keep a reader's color recognizable on very light and very dark paper."""
    raw = layout["accent"]
    rgb = [int(raw[n:n+2], 16) for n in (1, 3, 5)]
    brightness = sum(v * w for v, w in zip(rgb, (.299, .587, .114))) / 255
    dark = layout["style"] == "night"
    if dark and brightness < .57:
        rgb = [round(v * .44 + 255 * .56) for v in rgb]
    elif not dark and brightness > .56:
        rgb = [round(v * .45) for v in rgb]
    return "#" + "".join(f"{x:02x}" for x in rgb)


def _head(cfg, path, title, description, row):
    brand = cfg["brand"]
    base = cfg["publish"]["baseUrl"]
    url = base + path
    layout = cfg["theme"]
    graph = {"@context": "https://schema.org", "@type": "Article" if row else "CollectionPage",
             "name": title, "url": url, "description": description, "inLanguage": language(cfg),
             "isPartOf": {"@type": "WebSite", "name": brand["name"], "url": base},
             "author": {"@type": "Organization", "name": brand["byline"]}}
    if row:
        graph.update(headline=row["title"], datePublished=row["issue"], citation=row["url"],
                     articleSection=row["section"])
    graph_text = json.dumps(graph, ensure_ascii=False, sort_keys=True).replace("<", "\\u003c")
    style = posixpath.relpath("style.css", path or ".")
    script = policy = ""
    if cfg.get("reader"):
        policy = "script-src 'self'; img-src https:; "
        script = f'<script defer src="{posixpath.relpath("reader.js", path or ".")}"></script>'
    return f"""<!doctype html>
<html lang="{language(cfg)}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'self' 'unsafe-inline'; {policy}base-uri 'none'; form-action 'none'">
<meta name="referrer" content="no-referrer">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<meta name="author" content="{esc(brand['byline'])}">
<meta property="og:site_name" content="{esc(brand['name'])}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:type" content="{'article' if row else 'website'}">
<meta property="og:url" content="{esc(url)}">
<meta property="og:description" content="{esc(description)}">
<link rel="canonical" href="{esc(url)}">
<link rel="alternate" type="application/rss+xml" href="{esc(base)}rss.xml">
<link rel="alternate" type="application/atom+xml" href="{esc(base)}atom.xml">
<link rel="stylesheet" href="{style}">
<script type="application/ld+json">{graph_text}</script>{script}
</head><body class="{layout['style']}" style="--accent:{_accent(layout)}">"""


def _frame(cfg, path, day, title, body, topics, row=None):
    brand = cfg["brand"]
    link = _links(path)
    label = title + " · " + brand["name"]
    head = _head(cfg, path, label, row["summary"] if row else brand["description"], row)
    t = Copy(language(cfg))
    nav = link("", t("新一期", "Latest"), True)
    nav += "".join(link("topics/" + topic["id"] + "/", topic["name"], True) for topic in topics)
    nav += link("archive/", t("搜索与收藏", "Search & saved") if cfg.get("reader") else t("过往期次", "Past editions"), True)
    support = support_link(cfg.get("press", {}).get("support"))
    plate = folio_plate() if cfg.get("press", {}).get("theme") == "folio" else _drawing()
    demo = (urlsplit(cfg["publish"]["baseUrl"]).hostname or "").lower().split(".")
    note = t("虚构样刊 · ", "Fictional sample · ") if ".".join(demo[-2:]) in ("example.org", "example.net", "example.com") else ""
    return f"""{head}
<header><div class="top"><span class="mark"><i></i>{note}{esc(brand["byline"])}</span>
<time datetime="{day}">{day.replace("-", " . ")}</time></div>
<div class="mast"><div><div class="logo">{link("", brand["name"])}</div>
<p>{esc(brand["description"])}</p></div>{plate}</div>
<nav aria-label="{t('栏目', 'Sections')}">{nav}</nav></header>
<main>{body}</main>
<footer><span>{esc(brand["name"])}　/　{esc(brand["byline"])}</span>
{support}{link("archive/", t("归档", "Archive"))}<a href="{posixpath.relpath('rss.xml',path or '.')}">RSS</a>
<a href="{posixpath.relpath('atom.xml',path or '.')}">Atom</a></footer></body></html>
"""


def _save(row, t):
    return f'<button type="button" data-save="{article_path(row)}" hidden>☆ {t("收藏", "Save")}</button>'


def _card(link, row, index, t, single=False):
    lead = index == 1
    kind = "single" if single else ("lead" if lead else "brief")
    number = "" if single else f'<span class="number">{index:02}</span>'
    title = (f'<h1>{esc(row["title"])}</h1>' if single else
             f'<h2>{link(article_path(row), row["title"])}</h2>')
    why = (f'<aside class="reason"><b>{t("为什么值得读", "Why read this")}</b>{esc(row["whyRead"])}</aside>'
           if row["whyRead"] else "")
    if lead and not single and not why:
        kind = "lead no-note"
    source = _external(row["sourceUrl"], row["sourceName"])
    original = _external(row["url"], t("原文 ↗", "Original ↗"))
    section = link("topics/" + row["interest"] + "/", row["section"])
    day_link = link("issues/" + row["issue"] + "/", t.edition(row["issue"]))
    return f"""<article class="{kind}"><div>
<div class="tags">{number}{section}<time datetime="{row["date"]}">{t("来源日期", "Source date")} {row["date"]}</time></div>
{title}<p>{esc(row["summary"])}</p>{features(row, single, t) if row.get("reader") else ""}
<div class="meta">{source}{original}{day_link}{_save(row, t) if row.get("reader") else ""}</div></div>{why}</article>"""


def _listing(path, heading, rows, t, modules=None):
    link = _links(path)
    cover, guide, blocks = issue_modules(modules or {}, rows, link, article_path, t)
    cards = [_card(link, row, n, t) for n, row in enumerate(rows, 1)]
    if guide:
        cards.insert(1, guide)
    return (f'<div class="caption"><h1>{esc(heading)}</h1><span class="eyebrow">{t.count(len(rows), pad=True)}</span></div>'
            f'{cover}<div class="grid">{"".join(cards)}</div>{blocks}')


def render(cfg, issues):
    t = Copy(language(cfg))
    if not issues:
        raise ValueError(t("没有稿件入选。请用 plan 检查日期、关键词、审核状态和配额。",
                           "No stories selected. Use plan to check dates, keywords, approvals and limits."))
    latest = max(issues)
    days = sorted(issues, reverse=True)
    rows = [row for day in days for row in issues[day]]
    present = {r["interest"] for r in rows}
    topics = [t for t in cfg["interests"] if t["id"] in present]
    modules, css = prepare_press(cfg.get("press", {}))
    files = {"style.css": Path(__file__).with_name("style.css").read_bytes() + css}
    if cfg.get("reader"):
        files["reader.js"] = t.script(Path(__file__).with_name("reader.js").read_text(encoding="utf-8")).encode()
        files["style.css"] += Path(__file__).with_name("reader.css").read_bytes()
    if t.english:
        files["style.css"] += Path(__file__).with_name("english.css").read_bytes()
    pages = {}

    def page(path, title, day, body, row=None):
        if path in pages:
            raise ValueError("duplicate page URL")
        pages[path] = day
        files[path + "index.html"] = _frame(cfg, path, day, title, body, topics, row).encode()

    page("", t("新一期", "Latest"), latest, _listing("", t("本期选读", "In this edition"), issues[latest], t, modules))
    archive = f'<div class="caption"><h1>{t("过往期次", "Past editions")}</h1></div>'
    if cfg.get("reader"):
        archive += f"""<div class="finder" hidden><label><input type="search" aria-label="{t('搜索所有期次', 'Search all editions')}"
 placeholder="{t('搜索标题、摘要、栏目、来源或日期', 'Search titles, summaries, sections, sources or dates')}"></label>
<button type="button" aria-pressed="false">{t("我的收藏", "Saved stories")}</button><output aria-live="polite"></output></div>
<div class="dates">"""
    for index, day in enumerate(days):
        path = f"issues/{day}/"
        group = issues[day]
        body = _listing(path, t.edition(day), group, t, modules)
        if cfg.get("reader"):
            link = _links(path)
            older = link(f"issues/{days[index+1]}/", t("← 上一期", "← Previous edition")) if index+1 < len(days) else ""
            newer = link(f"issues/{days[index-1]}/", t("下一期 →", "Next edition →")) if index else ""
            if older or newer:
                body += f'<div class="issue-switch">{older}<span></span>{newer}</div>'
        page(path, day, day, body)
        archive += (f'<div class="edition"><time>{_links("archive/")(path, day)}</time>'
                    f'<span>{esc(group[0]["title"])}</span><span>{t.count(len(group))}</span></div>')
    if cfg.get("reader"):
        archive += f'</div><h2>{t("全部文章", "All stories")}</h2>'
        archive += "".join(
            f'<div class="result"><a href="../{article_path(r)}index.html">'
            f'<small>{r["issue"]} · {esc(r["section"])} · {esc(r["sourceName"])}</small>'
            f'<strong>{esc(r["title"])}</strong><span hidden>{esc(r["summary"])}</span>'
            f'</a>{_save(r, t)}</div>' for r in rows)
    page("archive/", t("过往期次", "Past editions"), latest, archive)
    for topic in topics:
        path = "topics/" + topic["id"] + "/"
        group = [r for r in rows if r["interest"] == topic["id"]]
        page(path, topic["name"], group[0]["issue"], _listing(path, topic["name"], group, t))
    for row in rows:
        path = article_path(row)
        page(path, row["title"], row["issue"], _card(_links(path), row, 1, t, True), row)
    files.update(discovery_files(cfg, pages, [(article_path(r), r) for r in rows]))
    return files
