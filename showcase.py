"""Build the project's public demo. Never read the operator's publication files."""
import argparse
from collections import defaultdict
from html import escape
from pathlib import Path
import posixpath
import re
import sys
from urllib.parse import urlsplit

from curiosity import press
from curiosity.i18n import Copy, language
from curiosity.render import article_path
from curiosity.site import write_site
from showcase_pages import project_pages

ROOT = Path(__file__).resolve().parent
SAMPLE = ROOT / "examples/showcase"

BANNER_CSS = """
.showcase{display:flex;flex-wrap:wrap;align-items:center;gap:7px 18px;padding:12px 0;font-size:14px}
.showcase b{margin-right:auto;color:var(--accent)}
.showcase a{text-decoration:underline;text-underline-offset:4px}
.showcase+.top,.showcase+header .top{border-top-width:2px}
.notebook{margin:3em auto;max-width:42em}
.notebook h1{font-size:clamp(28px,4vw,44px);margin:12px 0 28px}
.notebook p{font:18px/2 var(--head)}
.notebook a{color:var(--accent);text-decoration:underline;text-underline-offset:5px}
.notebook section{border-top:1px solid var(--line);padding:18px 0}
.notebook small{font:14px/1.7 var(--sans);color:var(--gray)}
"""


def _ref(page, target):
    return posixpath.relpath(target, posixpath.dirname(page))


def _banner(page, folder, t, other):
    desk = _ref(page, "index.html") + "?lang=" + t.lang
    return (f'<div class="showcase"><b>{t("虚构样刊 · 仅供体验", "Fictional sample · For demonstration")}</b>'
            f'<a href="{_ref(page, folder + "index.html")}">{t("样刊首页", "Latest")}</a>'
            f'<a href="{_ref(page, folder + "archive/index.html")}">{t("浏览往期", "Past editions")}</a>'
            f'<a href="{desk}">{t("返回编辑台", "Open editor")}</a>'
            f'<a href="{_ref(page, "desk.html")}" download="desk.html">{t("下载编辑台", "Download editor")} ↓</a>'
            f'<a hreflang="{t("en", "zh-CN")}" href="{_ref(page, other)}">{t("English", "中文")}</a></div>')


def _source_page(path, title, body, folder, t, brand):
    return f"""<!doctype html>
<html lang="{t.lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'self' 'unsafe-inline';img-src 'self';base-uri 'none'">
<meta name="robots" content="noindex">
<title>{escape(title)} · {t("虚构来源", "Fictional source")}</title>
<link rel="stylesheet" href="{_ref(path, folder + 'style.css')}"></head>
<body class="paper" style="--accent:#08675d"><!--demo-->
<div class="top"><span class="mark"><i></i>{escape(brand)} · {t("虚构来源材料", "Fictional source material")}</span></div>
<main class="notebook"><small>{t("以下记录为本样刊创作，不作为事实依据。", "This record was written for the fictional sample. It is not factual evidence.")}</small>
<h1>{escape(title)}</h1>{body}</main></body></html>
""".encode()


def _edition(base_url, folder, directory):
    settings = press.read(directory / "paper.json")
    t = Copy(language(settings))
    notebooks = press.read(directory / "notebooks.json")
    result = {}
    # Pair articles by their original slug, even though localized URLs have different hashes.
    page_ids = {}
    paper = dict(settings, support=None, description=t("虚构样刊 · ", "Fictional sample · ") + settings["description"])
    root = press.profile(paper, base_url)["publish"]["baseUrl"]
    if urlsplit(root).scheme != "https":
        raise ValueError("showcase needs an HTTPS base URL")
    editions = sorted(press.archive(directory), key=lambda issue: issue["date"], reverse=True)
    sources = defaultdict(list)
    links = {}
    issues = []
    for edition in editions:
        rows = []
        issues.append({"date": edition["date"], "articles": rows})
        for item in edition["articles"]:
            # Map only reserved source names and matching, local records into the demo.
            match = re.fullmatch(r"https://([a-z]+)\.example\.(?:org|net)/", item["sourceUrl"])
            slug = item["url"].removeprefix(item["sourceUrl"])
            if (not match or not item["url"].startswith(item["sourceUrl"])
                    or not re.fullmatch("[a-z]+(?:-[a-z]+)*", slug) or slug not in notebooks):
                raise ValueError("expected a fictional source and matching notebook")
            source = match[1]
            source_dir = f"{folder}sources/{source}/"
            home, path = source_dir + "index.html", source_dir + slug + "/index.html"
            row = dict(item, sourceUrl=root + source_dir, url=root + path.removesuffix("index.html"))
            article = folder + article_path(row) + "index.html"
            page_ids[slug] = article
            page_ids["topic/" + slug] = folder + "topics/" + press.section_id(item["section"]) + "/index.html"
            plate = ""
            if "image" in item:
                image = item["image"]
                if image["url"] != f"https://art.example.org/{slug}.svg" or image["page"] != item["url"]:
                    raise ValueError("expected the matching local illustration")
                art = SAMPLE / "art" / (slug + ".svg")
                if art.is_symlink() or art.parent.is_symlink():
                    raise ValueError("unexpected illustration symlink")
                asset = f"sample/art/{art.name}"
                result[asset] = art.read_bytes()
                row["image"] = dict(image, url=root + asset, page=row["url"])
                links[root + asset] = asset
                plate = (f'<figure class="plate"><img src="{_ref(path, asset)}" alt="{escape(image["alt"])}">'
                         f'<figcaption>{escape(image["credit"])} · {escape(image["license"])}</figcaption></figure>')
            rows.append(row)
            links[row["url"]] = path
            links[row["sourceUrl"]] = home
            title, *paragraphs = notebooks.pop(slug)
            sources[home].append((row, path, title))
            body = (f'<small><a href="{_ref(path, home)}">{escape(row["source"])}</a> · {escape(row["date"])}</small>'
                    + "".join(f'<p>{escape(p)}</p>' for p in paragraphs)
                    + plate + f'<a href="{_ref(path, article)}">← {t("回到报纸读推荐理由", "Back to the editor’s recommendation")}</a>')
            result[path] = _source_page(path, title, body, folder, t, paper["name"])
    if notebooks:
        raise ValueError("orphaned source records")
    for path, entries in sources.items():
        body = "".join(
            f'<section><small>{escape(row["date"])}</small><h2><a href="{_ref(path, target)}">'
            f'{escape(title)}</a></h2></section>' for row, target, title in entries
        )
        result[path] = _source_page(path, entries[0][0]["source"], body, folder, t, paper["name"])
    site = press.compile_site(paper, issues, root + folder)
    for name, data in site.items():
        path = folder + name
        if name.endswith(".html"):
            html = data.decode().replace("<header>", "<!--demo--><header>", 1)
            html = html.replace("</head>", '<meta name="robots" content="noindex"></head>', 1)
            # Keep image loads and source navigation offline, even in a nested checkout.
            html = html.replace("img-src https:;", "img-src 'self';")
            for remote, target in links.items():
                attr = "src" if target.endswith(".svg") else "href"
                html = html.replace(f'{attr}="{escape(remote)}"', f'{attr}="{_ref(path, target)}"')
            data = html.encode()
        result[path] = data
    result[folder + "style.css"] += BANNER_CSS.encode()
    return t, result, page_ids


def build(base_url):
    # Validate the base URL with the same rules used for sample articles.
    base = press.profile(press.read(SAMPLE / "paper.json"), base_url)["publish"]["baseUrl"]
    result = project_pages(base)
    editions = {"sample/": _edition(base_url, "sample/", SAMPLE),
                "sample/en/": _edition(base_url, "sample/en/", SAMPLE / "en")}
    for folder, (t, pages, ids) in editions.items():
        other = "sample/" if t.english else "sample/en/"
        _, targets, counterparts = editions[other]
        if ids.keys() != counterparts.keys():
            raise ValueError("mismatched fictional editions")
        translations = {path: counterparts[key] for key, path in ids.items()}
        for page, data in pages.items():
            if page.endswith(".html"):
                alternate = translations.get(page, other + page.removeprefix(folder))
                if alternate not in targets:
                    raise ValueError("missing translated page")
                data = data.replace(b"<!--demo-->", _banner(page, folder, t, alternate).encode(), 1)
            result[page] = data
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        files = build(args.base_url)
        write_site(args.output, files)
    except (OSError, ValueError) as error:
        print(f"showcase failed: {error}", file=sys.stderr)
        return 1
    print(f"Built editor and fictional sample ({len(files)} files).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
