"""Gate deployments from the private inbox and check their public result."""
from http.client import HTTPException
import json
from pathlib import Path

from . import automation, press
from .render import article_path
from .site import fingerprint


def seal(root, output):
    path = root / ".press-approval.json"
    if not path.exists() and not path.is_symlink():
        return
    packet = press.read(root / "press.json")
    record = press.read(path)
    files = {p.relative_to(output).as_posix(): p.read_bytes() for p in output.rglob("*") if p.is_file()}
    issue = packet["issue"]
    latest = max(press.archive(root), key=lambda i: i["date"])
    expected = dict(date=latest["date"], count=len(latest["articles"]), sha256=fingerprint(files))
    if (issue != latest or packet["paper"] != press.read(root / "paper.json")
            or record != expected or type(record["count"]) is not int):
        raise ValueError("Review the latest edition again. This build differs from the approved site.")
    press.save(output / "edition-check.json", expected)


def check_online(base, record, files, issue):
    """Read only from the configured Pages origin, never from an article link."""
    try:
        if press.decode(automation._request(base+"edition-check.json")) != record:
            raise ValueError("deployment pending")
        paths = ["index.html", "issues/"+issue["date"]+"/index.html", "rss.xml", "atom.xml", "sitemap.xml",
                 "reader.js", "style.css"] + [article_path(a)+"index.html" for a in issue["articles"]]
        for path in paths:
            if automation._request(base+path.removesuffix("index.html"), limit=len(files[path])) != files[path]:
                raise ValueError("public content changed")
    except HTTPException:
        raise ValueError("could not verify public version") from None


if __name__ == "__main__":
    seal(Path("."), Path("out"))
