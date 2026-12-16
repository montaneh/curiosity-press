"""Render static pages. Internal links also work when opening index.html locally."""
import hashlib
import json
import posixpath
from html import escape as esc
from pathlib import Path
from urllib.parse import urlsplit

from .features import features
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
             "name": title, "url": url, "description": description, "inLanguage": "zh-CN",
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
<html lang="zh-CN"><head><meta charset="utf-8">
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
    nav = link("", "新一期", True)
    nav += "".join(link("topics/" + t["id"] + "/", t["name"], True) for t in topics)
    nav += link("archive/", "搜索与收藏" if cfg.get("reader") else "过往期次", True)
    support = support_link(cfg.get("press", {}).get("support"))
    plate = folio_plate() if cfg.get("press", {}).get("theme") == "folio" else _drawing()
    demo = (urlsplit(cfg["publish"]["baseUrl"]).hostname or "").lower().split(".")
    note = "虚构样刊 · " if ".".join(demo[-2:]) in ("example.org", "example.net", "example.com") else ""
    return f"""{head}
<header><div class="top"><span class="mark"><i></i>{note}{esc(brand["byline"])}</span>
<time datetime="{day}">{day.replace("-", " . ")}</time></div>
<div class="mast"><div><div class="logo">{link("", brand["name"])}</div>
<p>{esc(brand["description"])}</p></div>{plate}</div>
<nav aria-label="栏目">{nav}</nav></header>
<main>{body}</main>
<footer><span>{esc(brand["name"])}　/　{esc(brand["byline"])}</span>
{support}{link("archive/", "归档")}<a href="{posixpath.relpath('rss.xml',path or '.')}">RSS</a>
<a href="{posixpath.relpath('atom.xml',path or '.')}">Atom</a></footer></body></html>
"""


def _save(row):
    return f'<button type="button" data-save="{article_path(row)}" hidden>☆ 收藏</button>'


def _card(link, row, index, single=False):
    lead = index == 1
    kind = "single" if single else ("lead" if lead else "brief")
    number = "" if single else f'<span class="number">{index:02}</span>'
    title = (f'<h1>{esc(row["title"])}</h1>' if single else
             f'<h2>{link(article_path(row), row["title"])}</h2>')
    why = (f'<aside class="reason"><b>为什么值得读</b>{esc(row["whyRead"])}</aside>'
           if row["whyRead"] else "")
    if lead and not single and not why:
        kind = "lead no-note"
    source = _external(row["sourceUrl"], row["sourceName"])
    original = _external(row["url"], "原文 ↗")
    section = link("topics/" + row["interest"] + "/", row["section"])
    day_link = link("issues/" + row["issue"] + "/", row["issue"] + " 期")
    return f"""<article class="{kind}"><div>
<div class="tags">{number}{section}<time datetime="{row["date"]}">来源日期 {row["date"]}</time></div>
{title}<p>{esc(row["summary"])}</p>{features(row, single) if row.get("reader") else ""}
<div class="meta">{source}{original}{day_link}{_save(row) if row.get("reader") else ""}</div></div>{why}</article>"""


def _listing(path, heading, rows, modules=None):
    link = _links(path)
    cover, guide, blocks = issue_modules(modules or {}, rows, link, article_path)
    cards = [_card(link, row, n) for n, row in enumerate(rows, 1)]
    if guide:
        cards.insert(1, guide)
    return (f'<div class="caption"><h1>{esc(heading)}</h1><span class="eyebrow">{len(rows):02} 篇</span></div>'
            f'{cover}<div class="grid">{"".join(cards)}</div>{blocks}')


def render(cfg, issues):
    if not issues:
        raise ValueError("没有稿件入选。请用 plan 检查日期、关键词、审核状态和配额。")
    latest = max(issues)
    days = sorted(issues, reverse=True)
    rows = [row for day in days for row in issues[day]]
    present = {r["interest"] for r in rows}
    topics = [t for t in cfg["interests"] if t["id"] in present]
    modules, css = prepare_press(cfg.get("press", {}))
    files = {"style.css": Path(__file__).with_name("style.css").read_bytes() + css}
    if cfg.get("reader"):
        files["reader.js"] = Path(__file__).with_name("reader.js").read_bytes()
        files["style.css"] += Path(__file__).with_name("reader.css").read_bytes()
    pages = {}

    def page(path, title, day, body, row=None):
        if path in pages:
            raise ValueError("duplicate page URL")
        pages[path] = day
        files[path + "index.html"] = _frame(cfg, path, day, title, body, topics, row).encode()

    page("", "新一期", latest, _listing("", "本期选读", issues[latest], modules))
    archive = '<div class="caption"><h1>过往期次</h1></div>'
    if cfg.get("reader"):
        archive += """<div class="finder" hidden><label><input type="search" aria-label="搜索所有期次"
 placeholder="搜索标题、摘要、栏目、来源或日期"></label>
<button type="button" aria-pressed="false">我的收藏</button><output aria-live="polite"></output></div>
<div class="dates">"""
    for index, day in enumerate(days):
        path = f"issues/{day}/"
        group = issues[day]
        body = _listing(path, day + " 期", group, modules)
        if cfg.get("reader"):
            link = _links(path)
            older = link(f"issues/{days[index+1]}/", "← 上一期") if index+1 < len(days) else ""
            newer = link(f"issues/{days[index-1]}/", "下一期 →") if index else ""
            if older or newer:
                body += f'<div class="issue-switch">{older}<span></span>{newer}</div>'
        page(path, day, day, body)
        archive += (f'<div class="edition"><time>{_links("archive/")(path, day)}</time>'
                    f'<span>{esc(group[0]["title"])}</span><span>{len(group)} 篇</span></div>')
    if cfg.get("reader"):
        archive += '</div><h2>全部文章</h2>'
        archive += "".join(
            f'<div class="result"><a href="../{article_path(r)}index.html">'
            f'<small>{r["issue"]} · {esc(r["section"])} · {esc(r["sourceName"])}</small>'
            f'<strong>{esc(r["title"])}</strong><span hidden>{esc(r["summary"])}</span>'
            f'</a>{_save(r)}</div>' for r in rows)
    page("archive/", "过往期次", latest, archive)
    for topic in topics:
        path = "topics/" + topic["id"] + "/"
        group = [r for r in rows if r["interest"] == topic["id"]]
        page(path, topic["name"], group[0]["issue"], _listing(path, topic["name"], group))
    for row in rows:
        path = article_path(row)
        page(path, row["title"], row["issue"], _card(_links(path), row, 1, True), row)
    files.update(discovery_files(cfg, pages, [(article_path(r), r) for r in rows]))
    return files
