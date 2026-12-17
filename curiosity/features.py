"""Optional editorial notes and rights-cleared images for selected articles."""
from html import escape
from urllib.parse import urlsplit

from .i18n import Copy
from .config import _shape, _text, public_url


def validate_features(row):
    if "note" in row:
        note = row["note"]
        _shape(note, "title text", "note")
        _text(note["title"], "note.title", 120)
        _text(note["text"], "note.text", 20000)
    if "image" in row:
        image = row["image"]
        _shape(image, "url alt credit license page", "image")
        for key in ("url", "page"):
            if urlsplit(public_url(image[key])).scheme != "https":
                raise ValueError("image links must use HTTPS")
        for key in ("alt", "credit", "license"):
            _text(image[key], "image." + key, 512)
    return row


def features(row, single, t=None):
    t = t or Copy("zh-CN")
    validate_features(row)
    html = ""
    if "image" in row:
        pic = {k: escape(v) for k, v in row["image"].items()}
        html += (f'<figure class="plate"><img src="{pic["url"]}" alt="{pic["alt"]}" '
                 'loading="lazy" decoding="async" referrerpolicy="no-referrer">'
                 f'<figcaption>{pic["credit"]} · {pic["license"]} · '
                 f'<a href="{pic["page"]}" rel="noreferrer noopener">{t("图片出处", "Image credit")} ↗</a>'
                 '</figcaption></figure>')
    if "note" in row:
        note = row["note"]
        opened = " open" if single else ""
        html += (f'<details class="annotation"{opened}><summary>{escape(note["title"])}</summary>'
                 f'<p>{escape(note["text"])}</p></details>')
    return html
