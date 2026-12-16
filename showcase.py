"""Build the project's public demo. Never read the operator's publication files."""
import argparse
from collections import defaultdict
from html import escape
from pathlib import Path
import posixpath
import sys
from urllib.parse import urlsplit

from curiosity import press
from curiosity.render import article_path
from curiosity.site import write_site

ROOT = Path(__file__).resolve().parent
# The previous edition and source notebooks are fiction, like examples/press.json.
PREVIOUS = {
    "date": "2026-12-09",
    "articles": [
        {
            "title": "一座灯塔，两条海岸线", "date": "2026-12-09", "section": "海岸生态",
            "source": "潮间带手记", "sourceUrl": "https://station.example.org/",
            "url": "https://station.example.org/lighthouse",
            "summary": "在旧灯塔窗边固定一块透明画板，间隔六小时描下两条海岸线。两次都能看见的那块礁石，退潮后竟然可以从岸边走到。",
            "whyRead": "把灯塔栏杆当作固定参照，就能看出水位变化给步行路线带来的影响。",
        },
        {
            "title": "谁把街角的路画弯了？", "date": "2026-12-08", "section": "城市设计",
            "source": "街角制图室", "sourceUrl": "https://studio.example.org/",
            "url": "https://studio.example.org/shortcut",
            "summary": "市场门前的草坪里有一道弧线。清晨摊主打开侧门，送货的小车从车站沿弧线穿过。九点侧门一关，后来的人绕去走铺好的路。",
            "whyRead": "一张标上开门时间的地图，能多解释一条每天只出现三小时的路。",
        },
        {
            "title": "木栈桥下的第二声脚步", "date": "2026-12-09", "section": "声音档案",
            "source": "声音地图", "sourceUrl": "https://sound.example.net/",
            "url": "https://sound.example.net/echo",
            "summary": "人在旧桥上走过，停在第五块板上。桥头的录音里只有一声，桥下却能听见两声。换一双软底鞋再走，第二声轻了许多。",
            "whyRead": "桥下的声音来得略晚。怎样区分一块松动的板和水面反射的声音？",
        },
    ],
}

NOTES = {
    "steps": (
        "第七级台阶的一周",
        "周一退潮后，在海堤的第七级台阶贴上两条纸尺。一条靠近灯杆投下的阴影，一条在西侧。照着每一道石缝，在纸上画出青苔最上端的位置。",
        "周四下过雨，湿痕一直铺到上面三级。等表面晾干，青苔边缘又清楚起来。把七张图沿着石缝对齐，背阴处的绿色比西侧多越过两道缝。下一轮还要同时记下潮位。"),
    "planks": (
        "雨天测绘图的背面",
        "留下旧照片时，拍摄者站在系船柱边，照片下沿能数到五颗钉帽。修过码头之后，再从同一个位置拍照，五颗钉帽还在，木板的接缝却转了九十度。",
        "雨后十分钟回看，过去沿岸延伸的水线断开了。粉笔圈出的几处浅水都在木板端头。两次降雨的雨量没有精确记录，暂时还不能比较哪种铺法排水更快。"),
    "ferry": (
        "渡轮的声音时间表",
        "把跳板落下的一声金属响当作零点。往前四十秒，浮桥边的麦克风先收到缆绳低沉的摩擦声。候船室里几把椅子向后挪，接着是连续的脚步声。离零点还有十二秒时，广播才开始。",
        "两条录音轨在零点重合。只听候船室的轨道，旅客仿佛在安静中突然起身。叠上浮桥声，就多了一条可以追问的线索。"),
    "lighthouse": (
        "窗边的两张描图",
        "把一张透明片贴到灯塔朝东的窗上，先用三个点标出栏杆和远处的屋脊，再画出浪花碰到岩石的位置。六小时后换一张透明片，仍旧对准那三个点。",
        "第一张图里的礁石像逗号，四周全是水。第二张图里，逗号的尾巴连上了一条浅色的石脊。把两图叠在一起，才看清岸边那条窄路藏在哪里。"),
    "shortcut": (
        "一把钥匙与两条小路",
        "清晨六点，水果摊主用钥匙打开蓝色侧门。车站到侧门只隔一片草坪。挑着扁担的人走弧线，轮子压过草坪时也会绕开中心那块凸起的石头。",
        "九点，门被锁上。再来的送货人沿着有树荫的铺装路往正门走。草地上的弧线还很清楚，只有路口不再有人停下。"),
    "echo": (
        "桥下的录音单",
        "沿着旧桥走十步，在第五块板上停一下。桥头的录音里只听见一声。桥下那条录音里，先是沉闷的咚，紧接着是一声轻一些的嗒。",
        "换一双软底鞋再走，第二声变得很轻。暂时还分不开鞋底、木板和潮位的影响，录音单上给下一次低潮留了一个空格。"),
}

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


def _banner(page):
    return (f'<div class="showcase"><b>虚构样刊 · 仅供体验</b>'
            f'<a href="{_ref(page, "sample/index.html")}">样刊首页</a>'
            f'<a href="{_ref(page, "sample/archive/index.html")}">浏览往期</a>'
            f'<a href="{_ref(page, "index.html")}">返回编辑台</a>'
            f'<a href="{_ref(page, "desk.html")}" download="desk.html">下载编辑台 ↓</a></div>')


def _source_page(path, title, body):
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'self' 'unsafe-inline';base-uri 'none'">
<meta name="robots" content="noindex">
<title>{escape(title)} · 虚构来源</title>
<link rel="stylesheet" href="{_ref(path, 'sample/style.css')}"></head>
<body class="paper" style="--accent:#08675d">{_banner(path)}
<div class="top"><span class="mark"><i></i>潮汐观察报 · 虚构来源材料</span></div>
<main class="notebook"><small>以下记录为本样刊创作，不作为事实依据。</small>
<h1>{escape(title)}</h1>{body}</main></body></html>
""".encode()


def build(base_url):
    packet = press.read(ROOT / "examples/press.json")
    desk = (ROOT / "desk.html").read_bytes()
    result = {"index.html": desk, "desk.html": desk}
    paper = dict(packet["paper"], support=None, description="虚构样刊 · " + packet["paper"]["description"])
    root = press.profile(paper, base_url)["publish"]["baseUrl"]
    if urlsplit(root).scheme != "https":
        raise ValueError("showcase needs an HTTPS base URL")
    editions = [packet["issue"], PREVIOUS]
    sources = defaultdict(list)
    links = {}
    issues = []
    for edition in editions:
        rows = []
        issues.append({"date": edition["date"], "articles": rows})
        for item in edition["articles"]:
            # Positive allowlist: only the fictional articles with local source material.
            slug = urlsplit(item["url"]).path.strip("/")
            if slug not in NOTES or "image" in item:
                raise ValueError("demo article needs a matching fictional notebook and no remote media")
            source = urlsplit(item["sourceUrl"]).hostname.split(".")[0]
            if source not in ("station", "studio", "sound"):
                raise ValueError("unexpected demo source")
            folder = f"sample/sources/{source}/"
            home, path = folder + "index.html", folder + slug + "/index.html"
            if path in result:
                raise ValueError("duplicate notebook")
            row = dict(item, sourceUrl=root + folder, url=root + path.removesuffix("index.html"))
            rows.append(row)
            links[row["url"]] = path
            links[row["sourceUrl"]] = home
            sources[home].append((row, path))
            title, *paragraphs = NOTES[slug]
            body = (f'<small><a href="{_ref(path, home)}">{escape(row["source"])}</a> · {escape(row["date"])}</small>'
                    + "".join(f'<p>{escape(p)}</p>' for p in paragraphs)
                    + f'<a href="{_ref(path, "sample/" + article_path(row) + "index.html")}">← 回到报纸读推荐理由</a>')
            result[path] = _source_page(path, title, body)
    for path, entries in sources.items():
        body = "".join(
            f'<section><small>{escape(row["date"])}</small><h2><a href="{_ref(path, target)}">'
            f'{escape(row["title"])}</a></h2></section>' for row, target in entries
        )
        result[path] = _source_page(path, entries[0][0]["source"], body)
    site = press.compile_site(paper, issues, root + "sample/")
    for name, data in site.items():
        path = "sample/" + name
        if name.endswith(".html"):
            html = data.decode().replace("<header>", _banner(path) + "<header>", 1)
            html = html.replace("</head>", '<meta name="robots" content="noindex"></head>', 1)
            for remote, target in links.items():
                html = html.replace(f'href="{escape(remote)}"', f'href="{_ref(path, target)}"')
            data = html.encode()
        result[path] = data
    result["sample/style.css"] += BANNER_CSS.encode()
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
