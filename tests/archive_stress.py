"""Optional reproducible acceptance check for a month of fictional daily issues."""
from datetime import date, timedelta
from pathlib import Path
import sys
import time
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from curiosity import press
from curiosity.site import fingerprint


def run():
    packet = press.read(ROOT / "examples" / "press.json")
    articles = packet["issue"]["articles"]
    days = []
    count = 0
    for d in range(30):
        day = str(date(2026, 11, 17) + timedelta(days=d))
        rows = []
        for i in range(100 if d == 29 else 35):
            item = articles[i % len(articles)]
            rows.append(dict(item, date=day, title=f"{day} / {i+1} · " + item["title"],
                             url=item["url"] + f"/{day}/{i+1}"))
        days.append(dict(date=day, articles=rows))
        count += len(rows)
    baseline = None
    for _ in range(2):
        start = time.monotonic()
        site = press.compile_site(packet["paper"], days)
        digest = fingerprint(site)
        assert baseline in (None, digest)
        baseline = digest
        assert sum(k.startswith("articles/") for k in site) == count
        assert len(ET.fromstring(site["rss.xml"]).findall("channel/item")) == count
        assert sum(k.startswith("issues/") for k in site) == len(days)
        assert days[-1]["date"].encode() in site["index.html"]
        assert days[0]["date"].encode() in site["archive/index.html"]
        print(f"{len(days)} issues, {count} articles, {len(site)} files, {time.monotonic()-start:.2f}s, {digest}")
        del site


if __name__ == "__main__":
    run()
