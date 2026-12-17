"""Strict, self-contained profile schema. Unknown options are errors."""
import json
import re
from datetime import date
from pathlib import Path, PureWindowsPath
from urllib.parse import parse_qsl, urlsplit

from .i18n import language

_SLUG = re.compile(r"[a-z][a-z0-9-]{0,39}")
_BAD_TEXT = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\ud800-\udfff\ufffe\uffff]")


def _text(s, field, length=256):
    if not isinstance(s, str) or not s.strip() or len(s) > length or _BAD_TEXT.search(s):
        raise ValueError(f"{field} requires nonempty text of at most {length} characters")
    return s


def public_url(value):
    """Validate public-facing link syntax. No connection or DNS lookup is made."""
    _text(value, "URL", 4096)
    if re.search(r"""[\s\\<>"']""", value):
        raise ValueError("invalid URL characters")
    u = urlsplit(value)
    if u.scheme not in ("http", "https") or not u.hostname or u.username is not None:
        raise ValueError("expected an absolute HTTP(S) URL without credentials")
    if u.port == 0 or u.netloc.endswith(":") or "%" in u.netloc:
        raise ValueError("invalid URL authority")
    if ":" not in u.hostname:
        domain = u.hostname.encode("idna").decode().rstrip(".")
        if not all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", x, re.I)
                   for x in domain.split(".")):
            raise ValueError("invalid URL host")
    for key, _ in parse_qsl(u.query, keep_blank_values=True):
        if key.lower() in {"access_token", "token", "key", "api_key", "apikey", "password",
                           "signature", "x-amz-signature", "auth", "secret", "auth_token"}:
            raise ValueError("public links must not contain credentials")
    return value


def _shape(obj, fields, field):
    if not isinstance(obj, dict) or set(obj) != set(fields.split()):
        raise ValueError(f"{field} expects exactly these fields: {fields}")


def _integer(value, field, low=1, high=100):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{field} must be an integer in {low}..{high}")


def _array(value, name, minimum=1, maximum=100):
    if not isinstance(value, list) or not minimum <= len(value) <= maximum:
        raise ValueError(f"{name} must contain {minimum}..{maximum} entries")
    return value


def _words(values, name, minimum=1):
    for word in _array(values, name, minimum):
        _text(word, name, 128)
    if len(set(x.strip().casefold() for x in values)) != len(values):
        raise ValueError(f"duplicate term in {name}")


def _records(items, field, keys, maximum):
    ids = set()
    for obj in _array(items, field, maximum=maximum):
        _shape(obj, keys, field)
        key = _text(obj["id"], "id")
        if not _SLUG.fullmatch(key) or key in ids:
            raise ValueError(f"invalid or duplicate {field} id")
        ids.add(key)
        _text(obj["name"], field + ".name", 120)
        yield obj


def validate(c):
    fields = "version brand publish theme issues interests sources curation"
    _shape(c, fields + (" language" if isinstance(c, dict) and "language" in c else ""), "configuration")
    language(c)
    _integer(c["version"], "version", 1, 1)
    _shape(c["brand"], "name byline description", "brand")
    for k, v in c["brand"].items():
        _text(v, "brand." + k, 512 if k == "description" else 120)
    _shape(c["publish"], "baseUrl", "publish")
    url = public_url(c["publish"]["baseUrl"])
    if "?" in url or "#" in url or not re.fullmatch(r"(?:/[A-Za-z0-9_-]+)*/?", urlsplit(url).path):
        raise ValueError("baseUrl must have a clean path without query or fragment")
    c["publish"]["baseUrl"] = url.rstrip("/") + "/"
    _shape(c["theme"], "style accent", "theme")
    if c["theme"]["style"] not in ("paper", "mint", "night"):
        raise ValueError("unknown theme style")
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", _text(c["theme"]["accent"], "accent")):
        raise ValueError("accent must be #rrggbb")
    days = _array(c["issues"], "issues", maximum=366)
    for day in days:
        if date.fromisoformat(_text(day, "issue date")).isoformat() != day:
            raise ValueError("issue dates use YYYY-MM-DD")
    if days != sorted(set(days)):
        raise ValueError("issue dates must be strictly increasing")
    for topic in _records(c["interests"], "interests", "id name keywords limit", 32):
        _words(topic["keywords"], "keywords")
        _integer(topic["limit"], "interest limit")
    for src in _records(c["sources"], "sources", "id name url format file enabled", 32):
        public_url(src["url"])
        if src["format"] not in ("json", "rss", "atom") or type(src["enabled"]) is not bool:
            raise ValueError("invalid source format or enabled flag")
        name = _text(src["file"], "file", 512)
        if (PureWindowsPath(name).drive or "\\" in name or ":" in name
                or any(part in ("", ".", "..") for part in name.split("/"))):
            raise ValueError("file must be a safe relative path")
    if not any(src["enabled"] for src in c["sources"]):
        raise ValueError("enable at least one source")
    r = c["curation"]
    _shape(r, "minScore lookbackDays maxItems perSource requireApproval requireWhyRead exclude order", "curation")
    _integer(r["minScore"], "minScore", 0)
    _integer(r["lookbackDays"], "lookbackDays", 1, 365)
    for key in ("maxItems", "perSource"):
        _integer(r[key], key)
    for key in ("requireApproval", "requireWhyRead"):
        if type(r[key]) is not bool:
            raise ValueError(f"{key} must be a boolean")
    if r["order"] not in ("score", "latest"):
        raise ValueError("order must be score or latest")
    _words(r["exclude"], "exclude", 0)
    return c


def _unique(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError("duplicate JSON property")
        result[k] = v
    return result


def load_config(path: Path):
    if path.stat().st_size > 256 * 1024:
        raise ValueError("configuration exceeds 256 KiB")
    return validate(json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique))
