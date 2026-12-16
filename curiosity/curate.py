"""Transparent, deterministic issue selection independent of all presentation code."""
from collections import Counter
from datetime import date
from unicodedata import normalize
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from .sources import load_source


def text_key(value):
    return " ".join(normalize("NFKC", value).casefold().split())


def url_key(url):
    """Identity only. Preserve the actual attribution URL in the rendered article."""
    u = urlsplit(url)
    args = [(k, v) for k, v in parse_qsl(u.query, keep_blank_values=True)
            if not k.lower().startswith("utm_") and k.lower() not in {"gclid", "fbclid"}]
    return urlunsplit((u.scheme, u.netloc.lower(), u.path or "/", urlencode(sorted(args)), ""))


def load_candidates(root, cfg):
    rows = []
    for source in cfg["sources"]:
        if source["enabled"]:
            for item in load_source(root, source):
                if len(rows) >= 2500:
                    raise ValueError("at most 2500 candidates per build")
                rows.append(dict(item, source=source["id"], sourceName=source["name"],
                                 sourceUrl=source["url"]))
    return rows


def _rank(item, order):
    by_date = -date.fromisoformat(item["date"]).toordinal()
    by_score = -item["score"]
    rank = (by_score, by_date) if order == "score" else (by_date, by_score)
    return (*rank, url_key(item["url"]), item["source"], item["title"])


def _evaluate(row, day, rules, topics, exclusions):
    age = (day - date.fromisoformat(row["date"])).days
    if age < 0 or age >= rules["lookbackDays"]:
        return None, "outside_window"
    if rules["requireApproval"] and not row["approved"]:
        return None, "awaiting_approval"
    if rules["requireWhyRead"] and text_key(row["whyRead"]) in {
        "", text_key(row["title"]), text_key(row["summary"])
    }:
        return None, "needs_reason"
    if row["score"] < rules["minScore"]:
        return None, "low_score"
    hay = text_key("\n".join([row["title"], row["summary"], *row["tags"]]))
    if any(word in hay for word in exclusions):
        return None, "excluded"
    for topic, words in topics:
        if any(word in hay for word in words):
            return topic, None
    return None, "unmatched"


def select(cfg, rows):
    """Process oldest issue first and keep a URL at most once across this build."""
    rules = cfg["curation"]
    ranked = sorted(rows, key=lambda row: _rank(row, rules["order"]))
    topics = [(t, list(map(text_key, t["keywords"]))) for t in cfg["interests"]]
    exclusions = list(map(text_key, rules["exclude"]))
    issues, reports, seen = {}, {}, set()
    for day in cfg["issues"]:
        day_date = date.fromisoformat(day)
        chosen = []
        counts, sources, sections = Counter(), Counter(), Counter()
        for row in ranked:
            topic, reason = _evaluate(row, day_date, rules, topics, exclusions)
            if reason:
                counts[reason] += 1
                continue
            identity = url_key(row["url"])
            if identity in seen:
                counts["duplicate"] += 1
            elif len(chosen) >= rules["maxItems"]:
                counts["issue_full"] += 1
            elif sources[row["source"]] >= rules["perSource"]:
                counts["source_full"] += 1
            elif sections[topic["id"]] >= topic["limit"]:
                counts["interest_full"] += 1
            else:
                chosen.append(dict(row, interest=topic["id"], section=topic["name"], issue=day))
                seen.add(identity)
                sections[topic["id"]] += 1
                sources[row["source"]] += 1
                counts["selected"] += 1
        if chosen:
            issues[day] = chosen
        reports[day] = dict(counts)
    return issues, reports
