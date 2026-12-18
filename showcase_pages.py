"""Searchable pages for the upstream project, separate from all reader builds."""
from html import escape
import json
from pathlib import Path
import xml.etree.ElementTree as ET

from curiosity.discovery import SITEMAP
from curiosity.i18n import Copy

ROOT = Path(__file__).resolve().parent
OFFICIAL = "https://montaneh.github.io/curiosity-press/"
AUTHOR = "https://github.com/montaneh"
PROFILE = "montane/"
REPO = AUTHOR + "/curiosity-press"
# These are public proof-of-control markers, published only for this exact Pages prefix.
GOOGLE_META = '<meta name="google-site-verification" content="pxwPscisbnfcz3sreIPLxJZ7xypFa6J1LLYywjJhmsc">'
INDEXNOW = "67a6eb7c8efe11c2d5376ff1fa1338f6"
LANGS = {"zh-CN": "zh/", "en": "en/"}
DESK_TITLE = "Curiosity Press · 开源 AI 个人日报与周报编辑台"
NOINDEX = '<meta name="robots" content="noindex">'


def _head(base, path, title, description, photo, lang):
    url = base + path
    profile = path == PROFILE
    person = {
        "@type": "Person", "@id": base + PROFILE + "#person",
        "name": "Montane Huang", "alternateName": ["黄梦婷", "Montane", "Montane Hwang", "montaneh"],
        "url": base + PROFILE, "sameAs": [AUTHOR],
        "description": "Curiosity Press 发起人 · Creator of Curiosity Press",
    }
    software = {
        "@type": "SoftwareSourceCode", "@id": base + "#software",
        "name": "Curiosity Press", "url": base, "codeRepository": REPO,
        "author": {"@id": person["@id"]},
        "license": REPO + "/blob/main/LICENSE", "programmingLanguage": ["Python", "JavaScript"],
        "inLanguage": list(LANGS),
    }
    if not profile:
        software["description"] = description
    page = {"@type": "ProfilePage" if profile else "WebPage", "url": url, "name": title,
            "description": description, "inLanguage": list(LANGS) if profile else lang,
            "image": base + photo, "mainEntity": {"@id": (person if profile else software)["@id"]}}
    graph = {"@context": "https://schema.org", "@graph": [page, person, software]}
    data = json.dumps(graph, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    alternates = ""
    if path in LANGS.values():
        for tag, target in {**LANGS, "x-default": LANGS["en"]}.items():
            alternates += f'<link rel="alternate" hreflang="{tag}" href="{escape(base + target)}">\n'
    proof = GOOGLE_META if base == OFFICIAL and not path else ""
    author = '黄梦婷 (Montane Huang)' if lang == "zh-CN" else "Montane Huang (黄梦婷)"
    return f"""<title>{escape(title)}</title>
<meta name="description" content="{escape(description)}">
<meta name="author" content="{author}">
<meta name="robots" content="index,follow,max-image-preview:large">
<link rel="canonical" href="{escape(url)}">
{alternates}<meta property="og:type" content="{'profile' if profile else 'website'}">
<meta property="og:site_name" content="Curiosity Press">
<meta property="og:title" content="{escape(title)}">
<meta property="og:description" content="{escape(description)}">
<meta property="og:url" content="{escape(url)}">
<meta property="og:image" content="{escape(base + photo)}">
<meta property="og:locale" content="{'en_US' if lang == 'en' else 'zh_CN'}">
<meta name="twitter:card" content="summary_large_image">
{proof}
<script type="application/ld+json">{data}</script>"""


def _byline(lang, prefix=""):
    name = Copy(lang)("黄梦婷（Montane Huang）", "Montane Huang (黄梦婷)")
    return f'<a rel="author" href="{prefix}{PROFILE}">{name}</a>'


def _desk(base, download):
    """Keep the standalone editor intact and add public context only on Pages."""
    marker = NOINDEX + '\n<title>Curiosity Press · 创建我的日报网站</title>'
    source = download.decode()
    if source.count(marker) != 1 or source.count("</main>") < 1:
        raise ValueError("missing editor publication markers")
    head = _head(base, "", DESK_TITLE,
                 "用自己的 AI 和信任的信息来源制作日报或周报。Curiosity Press 是黄梦婷（Montane Huang）发起的开源个人报纸项目，支持定时备稿、人工审稿、网站发布和往期搜索。",
                 "previews/desk.jpg", "zh-CN")
    intro = f"""<aside class="project-intro">
<div lang="zh-CN"><h2>用自己的 AI，办一份好奇心日报</h2>
<p>Curiosity Press 是{_byline("zh-CN")}发起的开源个人报纸项目。在这里可以用一段话试做一期。想长期办报，可以让 AI 定时交稿，由你审核后更新同一个网站，保留每一期。</p>
<p class="subtle">发起人也使用 Montane 和 Montane Hwang 署名。<a href="{AUTHOR}">GitHub @montaneh ↗</a></p>
<a href="zh/">了解项目与每日发布流程 →</a>　<a lang="en" hreflang="en" href="en/">English guide</a></div>
<div lang="en"><h2>Bring your own AI. Publish your own newspaper.</h2>
<p>Curiosity Press is an open-source newspaper project by {_byline("en")}. Try a single edition here, or set up scheduled drafts in a private newsroom. Review each issue before it updates your website and archive.</p>
<p class="subtle">Also known as Montane and Montane Hwang. <a href="{AUTHOR}">GitHub @montaneh ↗</a></p>
<a href="en/">Explore the project and daily workflow →</a> · <a lang="zh-CN" hreflang="zh-CN" href="zh/">中文指南</a></div>
</aside>"""
    styles = """
.project-intro{border-top:1px solid var(--line);padding:24px 0 12px}
.project-intro>div{max-width:76ch}
.project-intro h2{font-size:clamp(22px,2.5vw,30px)}
.project-intro p{margin:10px 0 14px}
html[lang="en"] .project-intro>div[lang="zh-CN"],html[lang="zh-CN"] .project-intro>div[lang="en"]{display:none}
"""
    return (source.replace(marker, head, 1).replace("</style>", styles + "</style>", 1)
            .replace("</main>", "</main>\n" + intro, 1).encode())


def _guide(base, lang):
    t = Copy(lang)
    path = LANGS[lang]
    alt = t("en", "zh-CN")
    example = "../sample/" + t("", "en/")
    editor = "../?lang=" + lang
    preview = "previews/" + t("folio.jpg", "en-folio.jpg")
    title = t("Curiosity Press · 黄梦婷（Montane Huang）的开源 AI 个人日报项目",
              "Curiosity Press by Montane Huang | Start an AI-assisted newspaper")
    description = t(
        "Curiosity Press 是黄梦婷（Montane Huang）发起的开源个人日报和周报工具。用一段话告诉 AI 你的兴趣和来源，自定选稿规则，审稿后发布到自己的网站，随时更换 AI。",
        "Curiosity Press is an open-source newspaper tool by Montane Huang. Choose your sources and AI, review daily or weekly drafts and publish to a site you own.")
    steps = [
        (t("把兴趣写成问题", "Start with a question"),
         t("在编辑台写下想追问的事、常读的网址和选稿标准。复制指令，发给你常用的 AI。把回答粘回来，就能看到第一份样稿。普通聊天窗口就可以试做，无需 API 密钥。",
           "Give the editor your questions, trusted URLs and selection rules. Copy its prompt into your usual AI chat and paste the reply back for a preview. You can try an issue without an API key.")),
        (t("约好每天的交稿时间", "Arrange daily drafts"),
         t("下载项目，启动本机私人编辑部。首次保存前绑定自己的 GitHub Pages 网站。授权能在同一台电脑上定时工作的 AI 助手，或启用 RSS、Atom 订阅备稿。普通聊天窗口需要手动交稿。",
           "Download the project and start the local newsroom. Connect your GitHub Pages site before the first save. Authorize a local agent that can schedule work or enable RSS or Atom feeds. Ordinary chat requires a manual handoff.")),
        (t("你决定今天发什么", "Decide what to publish"),
         t("对照原文和往期，查看哪些来源没能访问，核实日期、证据和使用许可。你可以换头条、删稿或要求重写。确认版本后，同一个网址显示新刊，读者也能按日期搜索旧刊。",
           "Compare each story with the original and earlier coverage. Check missing sources, dates, evidence and permissions. Change the lead or ask for revisions. Approve the version you want. The same address now shows the new issue and a searchable archive.")),
    ]
    workflow = "".join(f"<li><h3>{label}</h3><p>{body}</p></li>" for label, body in steps)
    return f"""<!doctype html>
<html lang="{lang}"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="no-referrer">
{_head(base, path, title, description, preview, lang)}
<link rel="stylesheet" href="../previews/project.css">
</head><body>
<header><a class="mark" href="{editor}">Curiosity <i>Press</i></a>
<nav><a href="{REPO}">GitHub ↗</a><a lang="{alt}" hreflang="{alt}" href="../{LANGS[alt]}">{t("English","简体中文")}</a></nav></header>
<main>
<div class="lead">
<div>
<p class="kicker">{t("开源项目　/　个人出版", "Open source　/　Personal publishing")}</p>
<h1>{t("用自己的 AI，<br>办一份属于你的<br>好奇心日报。", "Your sources.<br>Your AI.<br>Your newspaper.")}</h1>
<p class="intro">{t('Curiosity Press 是', 'Curiosity Press is an open-source tool for daily and weekly newspapers by ')}{_byline(lang, "../")}{t('发起的开源个人日报和周报工具。你选来源、定栏目和取舍标准。AI 按要求准备稿件，你审过再发到自己的网站。', '. You choose the sources, sections and rules. Your AI drafts each issue. You review it and publish to your own website.')}</p>
<div class="actions"><a class="cta" href="{editor}">{t("试做我的第一期", "Try the editor")} →</a>
<a href="{REPO}#{t('私人编辑部','private-newsroom')}">{t("设置每日备稿", "Set up daily drafts")} ↗</a></div>
</div>
<figure><a href="{example}"><img src="../{preview}" width="{t(1800,1575)}" height="{t(2160,2023)}" alt="{t("《潮汐观察报》的渡轮头条插图和八个栏目", "The Tidal Observer front page with a ferry illustration and eight sections")}"></a>
<figcaption><a href="{example}">{t("翻开虚构样报《潮汐观察报》", "Read The Tidal Observer, a fictional demo")} ↗</a>
<a href="{example}archive/">{t("4 期 · 59 篇","4 issues · 59 stories")}</a></figcaption></figure>
</div>
<section><h2>{t("怎样让 AI 每天替你准备一份日报？","How do I get a draft each morning?")}</h2>
<blockquote>{t("“我做社区规划，想知道人们怎样使用海边的公共空间。请从我附上的观鸟站周报、设计师日志和社区通讯里，每天早上选最多五篇。合并转载，保留原文。每篇留给我一个可以去现场验证的问题。”", "“I plan public spaces. How do people use the waterfront? Each morning choose up to five stories from the bird observatory, design journals and community newsletters I’ve linked. Merge duplicates, link each original and give me a question to test on a walk.”")}</blockquote>
<ol>{workflow}</ol>
<a href="{REPO}/blob/main/START-HERE.md#{t("中文","english")}">{t("查看完整提示词和操作步骤","See the full prompt and setup instructions")} ↗</a></section>
<section class="qa"><h2>{t("换一个 AI，还能留下什么？","What if I change AI providers?")}</h2>
<p>{t("你的长期兴趣、来源清单、编辑规则、阅读档案和出版渠道都可以保留。普通对话可用 ChatGPT、Gemini 等能按要求返回稿件的助手。换工具后，把同一份办报要求交给它即可。私人编辑部的笔记和备份留在本机，发给 AI 的内容由你选择。","Your interests, source list, editorial rules, archive and publishing channel stay with you. Use a chat such as ChatGPT or Gemini that can return the requested format. Give a new assistant the same brief. Private notes and backups stay on your computer. Choose what to share with your AI.")}</p>
<h2>{t("可以用自己的品牌经营吗？","Can I publish under my own brand?")}</h2>
<p>{t("可以。自定刊名、配色、版式和网站地址。项目代码采用 MIT 许可，可修改、商用和贡献新模板。请保留许可声明，单独确认稿件、图片授权和托管服务的使用条件。", "Yes. Choose your masthead, palette, layout and address. The MIT license permits modifications and commercial use. Keep the license notice and check content rights and hosting terms separately.")}</p></section>
</main>
<footer><span>{t("发起人", "Creator")} · <a href="../{PROFILE}">Montane Huang</a> · {t("其他署名", "Also known as")} Montane / Montane Hwang</span>
<a href="{REPO}/blob/main/CONTRIBUTING.md#{t('中文','english')}">{t("贡献模板与创意","Contribute a theme or idea")} ↗</a>
<a href="{REPO}/blob/main/LICENSE">MIT</a></footer>
</body></html>""".encode()


def _profile(base):
    """One bilingual profile for the creator's public names and the project's origin."""
    title = "黄梦婷 Montane Huang · Curiosity Press 发起人 / Creator"
    description = ("黄梦婷（Montane Huang）是开源个人报纸项目 Curiosity Press 的发起人。"
                   "Montane Huang, also known as Montane and Montane Hwang, created Curiosity Press.")
    return f"""<!doctype html>
<html lang="zh-CN"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="no-referrer">
{_head(base, PROFILE, title, description, "previews/folio.jpg", "zh-CN")}
<link rel="stylesheet" href="../previews/project.css">
</head><body>
<header><a class="mark" href="../">Curiosity <i>Press</i></a>
<nav><a href="../zh/">项目介绍</a><a href="../en/" lang="en">About the project</a></nav></header>
<main>
<div class="lead">
<div>
<p class="kicker">项目发起人　/　<span lang="en">Creator</span></p>
<h1>黄梦婷<br><span lang="en">Montane Huang</span></h1>
<p class="intro">黄梦婷是开源个人报纸项目 <a href="../zh/">Curiosity Press</a> 的发起人，也使用 Montane 和 Montane Hwang 这两个名字。</p>
<p lang="en">Montane Huang (黄梦婷), also known as Montane and Montane Hwang, created <a href="../en/">Curiosity Press</a> to help people publish a daily or weekly newspaper from sources they trust.</p>
<div class="actions"><a class="cta" href="{AUTHOR}" rel="me">@montaneh · GitHub ↗</a>
<a href="{REPO}">项目源码 / Source ↗</a></div>
</div>
<figure><a href="../sample/"><img src="../sample/art/ferry.svg" width="800" height="520" alt="虚构样报《潮汐观察报》头版插画，晚班渡轮驶向码头"></a>
<figcaption><a href="../sample/">翻开虚构样报《潮汐观察报》 →</a>
<a href="../sample/en/" lang="en">The Tidal Observer · Demo →</a></figcaption></figure>
</div>
<section class="qa">
<h2>从马天尼 DAILY 到 Curiosity Press</h2>
<div><p>每天办报，最费心的是决定追踪什么、核对哪些原文、怎样向读者解释一条信息为什么值得读。黄梦婷把自己在马天尼 DAILY 的采编与审核经验整理成了一套人人都能使用的开源工具。</p>
<p>读者用一段话说明兴趣和来源。AI 准备待审稿，标出哪些来源没有读到。由办报人决定头条、取舍和发布时间。即使换了 AI，选稿规则、往期和网站仍然由自己掌握。</p>
<a href="../?lang=zh-CN">试做自己的好奇心日报 →</a></div>
<h2 lang="en">Why Montane built Curiosity Press</h2>
<div lang="en"><p>Editing a daily paper means deciding what to follow, checking original sources and explaining why each story deserves a reader’s time. Montane drew on that work at 马天尼 DAILY to build an open-source newsroom anyone can use.</p>
<p>Describe your interests and sources in a paragraph. Your AI drafts an issue and flags gaps in coverage. You choose the lead, make the cuts and decide when to publish. You can change assistants and keep your editorial rules, archive and website.</p>
<a href="../?lang=en">Create your first issue →</a></div>
</section>
</main>
<footer><span>Curiosity Press · 黄梦婷 / Montane Huang</span>
<a href="{REPO}/blob/main/CONTRIBUTING.md">参与项目 / Contribute ↗</a></footer>
</body></html>""".encode()


def project_pages(base):
    """Explicit allowlist. Never enumerate generated sample pages or user files."""
    download = (ROOT / "desk.html").read_bytes()
    pages = {"index.html": _desk(base, download), "desk.html": download,
             PROFILE + "index.html": _profile(base),
             "previews/project.css": (ROOT / "showcase.css").read_bytes()}
    for lang, path in LANGS.items():
        pages[path + "index.html"] = _guide(base, lang)
    for photo in ("folio.jpg", "en-folio.jpg", "desk.jpg"):
        pages["previews/" + photo] = (ROOT / "docs" / photo).read_bytes()
    site_map = ET.Element("urlset", xmlns=SITEMAP)
    for path in ("", *LANGS.values(), PROFILE):
        ET.SubElement(ET.SubElement(site_map, "url"), "loc").text = base + path
    ET.indent(site_map)
    pages["sitemap.xml"] = ET.tostring(site_map, encoding="utf-8", xml_declaration=True) + b"\n"
    if base == OFFICIAL:
        pages[INDEXNOW + ".txt"] = INDEXNOW.encode()
    return pages
