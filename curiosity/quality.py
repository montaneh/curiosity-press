"""Offline editorial preflight. The stdout report contains no supplied prose or URLs."""
import argparse
import ipaddress
import json
import re
import sys
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from .config import public_url
from .messages import english
from .i18n import LANGUAGES
from .curate import text_key, url_key
from .press import from_packet, read
from .sources import _day

_CHECKLIST = [
    "逐篇打开原文，核对标题、作者、链接、首发日期或更新时间，记录只看过摘要的条目。",
    "回到原文定位每个关键数字、比较对象和因果断言，区分研究结论、局限和编辑推测。",
    "合并重复报道，标明后续进展。确认推荐理由指出了具体观察、方法或问题。",
    "检查转载、配图和署名条件。确认赞助及收款地址属于本人认可的对象。",
    "核对选题覆盖范围、遗漏来源及访问失败项。另存审核记录，避免放入公开目录。",
]
_PLACEHOLDER = re.compile(
    r"\b(?:todo|tbd|lorem ipsum|placeholder|insert here|n/a)\b|待填写|待补充|待核实|待确认|此处填写", re.I)
_GENERIC = re.compile(
    r"(?:这篇文章|本文|这条新闻|这篇|它|内容|文章|非常|十分|真的|很|"
    r"有|很值得|值得|推荐|对你|你|会|建议|可以|大家|阅读|一读|看看|看|读|一下|"
    r"重要|有趣|精彩|价值|意义|值得关注|启发|帮助|参考|了解|关注|收藏|强烈|深入|学习|"
    r"this|article|and|a|is|very|great|interesting|useful|insightful|important|worth|your|"
    r"time|reading|read|must|it|you|should|recommended|recommend|highly|good|to|for|more)")
_DIGITS = re.compile(r"\d+(?:[.,]\d+)*%?")
_INVALID = (KeyError, ValueError, TypeError, AttributeError, IndexError, RecursionError, OverflowError)


def _compact(value):
    return re.sub(r"[\W_]+", "", text_key(value))


def _numbers(value):
    return set(_DIGITS.findall(text_key(value)))


def prose_checks(row, evidence=None):
    """Return rule IDs only. Evidence, if supplied, is an excerpt and title."""
    title, summary, reason = (row[k] for k in ("title", "summary", "whyRead"))
    errors = []
    if any(_PLACEHOLDER.search(value) for value in (summary, reason, title)):
        errors.append("placeholder")
    brief, why = _compact(summary), _compact(reason)
    if len(brief) < 5 or brief == _compact(title):
        errors.append("weak_summary")
    if len(why) < 8 or not _GENERIC.sub("", why):
        errors.append("generic_reason")
    if why and (why in _compact(title) or why in brief or len(brief) >= 8 and brief in why):
        errors.append("copied_reason")
    if evidence is not None:
        if _numbers(summary + " " + reason) - _numbers(evidence):
            errors.append("new_number")
    elif _numbers(reason) - _numbers(title + " " + summary):
        errors.append("new_number")
    return errors


_HINTS = {
    "invalid_input": "检查 UTF-8 JSON、文件大小和文件读取权限。",
    "invalid_history": "检查历史目录、文件名日期与归档文章链接。",
    "invalid_schema": "按期次格式检查字段类型、长度、样式和附加材料，再运行本地构建。",
    "unsafe_url": "改用无凭据的公开 HTTP(S) 链接。",
    "example_url": "上线前替换示例或测试域名。Pages 可自动替换报纸根地址。",
    "insecure_link": "如原站支持，请换用 HTTPS。",
    "not_public": "检查本地或非公开地址，不要向读者公开内部资源。",
    "homepage": "原文地址指向站点首页，请给出具体文章链接。",
    "invalid_date": "按 YYYY-MM-DD 填写有效日期，来源日期不能晚于本期。",
    "future_issue": "本期日期晚于当前 UTC 日期，确认是否计划提前出刊。",
    "older_source": "来源距本期超过七天，确认新进展或说明回顾价值。",
    "repeated_url": "原文已收录，检查追踪参数与旧期，去掉重复稿件。",
    "same_date": "同日已有不同存档，请核对是否要更正已有期次。",
    "similar_event": "标题较相似，请合并同一事件，或说明可核实的新进展。",
    "repeated_reason": "多篇推荐理由相同，请分别给出具体阅读线索。",
    "placeholder": "替换待填或待核实的内容。",
    "weak_summary": "用自己的话写出至少一个可核实细节。",
    "generic_reason": "给出一个具体观察、方法或问题，避免空泛推荐。",
    "copied_reason": "推荐理由与标题或摘要重叠，请补充独立视角。",
    "new_number": "推荐理由中的数字未在标题或摘要中找到，请对照原文复核。",
    "source_concentration": "单一来源占比偏高，请核对是否遗漏其他独立来源。",
    "excerpt_only": "只有自动摘录，请核对上下文、转载条件并补充编辑判断。",
    "event_date": "请区分事件发生日期与原文发布日期，避免自行补写时间线。",
    "claim_scope": "请回原文核实时间连续性、适用范围和因果表述。",
}


def _link_kind(url):
    try:
        parsed = urlsplit(public_url(url))
    except ValueError:
        return "unsafe_url"
    host = parsed.hostname.rstrip(".").lower()
    if ".".join(host.split(".")[-2:]) in {"example.org", "example.com", "example.net"} or (
            host.split(".")[-1] in {"example", "test", "invalid"}):
        return "example_url"
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        if "." not in host or host.endswith((".localhost", ".local", ".internal")):
            return "not_public"
    else:
        if not ip.is_global or ip.is_multicast:
            return "not_public"
    if parsed.scheme != "https":
        return "insecure_link"
    return None


def _grams(title):
    value = _compact(title)
    return {value[i:i+3] for i in range(len(value)-2)} if len(value) >= 8 else set()


def _archive(history, issue):
    seen, titles, conflict = set(), [], False
    if history is not None:
        if isinstance(history, list):
            records = ((row["date"], row) for row in reversed(history))
        else:
            if history.is_symlink() or not history.is_dir():
                raise ValueError
            records = ((path.stem, read(path)) for path in sorted(history.glob("*.json"), reverse=True))
        for name, prior in records:
            if _day(prior["date"]) != name or not isinstance(prior["articles"], list):
                raise ValueError
            if prior == issue:
                continue
            if prior["date"] == issue["date"]:
                conflict = True
            for row in prior["articles"]:
                seen.add(url_key(public_url(row["url"])))
                if len(titles) < 250 and len(row["title"]) <= 512:
                    titles.append(_grams(row["title"]))
    return seen, titles, conflict


def _review(packet, history, add, stats):
    paper, issue = packet["paper"], packet["issue"]
    articles = issue["articles"]
    if not isinstance(articles, list) or not 1 <= len(articles) <= 100:
        raise ValueError
    try:
        day = date.fromisoformat(_day(issue["date"]))
    except ValueError:
        add("invalid_date", error=True)
        return
    if day > datetime.now(timezone.utc).date():
        add("future_issue")
    try:
        seen, titles, conflict = _archive(history, issue)
    except (*_INVALID, OSError):
        add("invalid_history", error=True)
        seen, titles, conflict = set(), [], False
    if conflict:
        add("same_date", error=True)
    domains, reasons = Counter(), set()
    stats.update(articles=len(articles), historyLinks=len(seen))
    links = [("baseUrl", paper["baseUrl"])]
    if paper.get("support"):
        links.append(("support.url", paper["support"]["url"]))
    for field, url in links:
        if kind := _link_kind(url):
            add(kind, field=field, error=kind == "unsafe_url")
    for index, row in enumerate(articles, 1):
        if len(row["title"]) > 512:
            raise ValueError
        try:
            age = (day - date.fromisoformat(_day(row["date"]))).days
        except ValueError:
            age = -1
        if age < 0:
            add("invalid_date", index, error=True)
        elif age > 7:
            add("older_source", index)
        links = [("url", row["url"]), ("sourceUrl", row["sourceUrl"])]
        if row.get("image"):
            links.extend([("image.url", row["image"]["url"]), ("image.page", row["image"]["page"])])
        for field, url in links:
            if kind := _link_kind(url):
                add(kind, index, field, error=kind == "unsafe_url")
            if kind == "unsafe_url":
                continue
            if field == "sourceUrl":
                domains[urlsplit(url).hostname.removeprefix("www.")] += 1
            elif field == "url":
                identity = url_key(url)
                if identity in seen:
                    add("repeated_url", index, error=True)
                seen.add(identity)
                if (_link_kind(row["sourceUrl"]) != "unsafe_url" and identity == url_key(row["sourceUrl"])) or (
                        urlsplit(url).path in ("", "/") and not urlsplit(url).query):
                    add("homepage", index)
        grams = _grams(row["title"])
        if grams and any(2 * len(grams & prev) >= 0.75 * (len(grams) + len(prev)) for prev in titles):
            add("similar_event", index)
        titles.append(grams)
        for code in prose_checks(row):
            add(code, index)
        copy = row["title"] + " " + row["summary"]
        if re.search(r"\d{1,2}月\d{1,2}日|\d{4}-\d\d-\d\d", copy):
            add("event_date", index)
        if re.search(r"连续|一直|首次|唯一|必然|导致|证明|显著|\b(?:first ever|consecutive|causes?|proves?)\b", copy, re.I):
            add("claim_scope", index)
        why = _compact(row["whyRead"])
        if why in reasons:
            add("repeated_reason", index)
        reasons.add(why)
        if row["summary"].startswith(("订阅摘录 · ", "Feed excerpt · ")):
            add("excerpt_only", index)
    stats["sourceHosts"] = len(domains)
    if len(articles) >= 4 and max(domains.values(), default=0) >= 0.75 * len(articles):
        add("source_concentration")


def audit(packet, history=None, *, checklist=False, lang=None):
    findings, stats = [], {}

    def add(code, index=None, field=None, *, error=False):
        finding = dict(code=code, level="error" if error else "warning", hint=_HINTS[code])
        if index is not None:
            finding["article"] = index
        if field:
            finding["field"] = field
        findings.append(finding)

    if packet is None:
        add("invalid_input", error=True)
    else:
        try:
            _review(packet, history, add, stats)
            from_packet(packet)
        except _INVALID:
            add("invalid_schema", error=True)
    errors = sum(item["level"] == "error" for item in findings)
    result = dict(errors=errors, warnings=len(findings)-errors, stats=stats, findings=findings,
                  limits="仅作离线检查。未访问原文，未核实事实、作者、链接可用性、授权或来源覆盖完整性。")
    if checklist:
        result["checklist"] = _CHECKLIST
    paper = packet.get("paper") if isinstance(packet, dict) else None
    if lang == "en" or (lang is None and isinstance(paper, dict) and paper.get("language") == "en"):
        for finding in findings:
            finding["hint"] = english(finding["hint"])
        result["limits"] = english(result["limits"])
        if checklist:
            result["checklist"] = [english(item) for item in result["checklist"]]
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--history", type=Path)
    parser.add_argument("--lang", choices=LANGUAGES)
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--checklist", action="store_true")
    args = parser.parse_args(argv)
    try:
        packet = read(args.input)
    except (OSError, ValueError, RecursionError):
        packet = None
    report = audit(packet, args.history, checklist=args.checklist, lang=args.lang)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return int(bool(report["errors"] or args.strict and report["warnings"]))


if __name__ == "__main__":
    sys.exit(main())
