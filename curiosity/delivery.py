"""Explicit delivery to a personal public fork. Never check out remote code."""
from functools import wraps
import hashlib
import json
import os
import re
import subprocess
from http.client import HTTPException, HTTPSConnection
from pathlib import Path
from tempfile import TemporaryDirectory

from . import press
from .site import fingerprint

_UPSTREAM = "montaneh/curiosity-press"
_WORKFLOW = ".github/workflows/press.yml"
_APPROVAL = ".press-approval.json"
_MAIN = "refs/heads/main"
_TARGET = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,37}[a-z0-9])?/curiosity-press", re.ASCII | re.I)
_SHA = re.compile("[0-9a-f]{40}")


class DeliveryError(ValueError):
    """Displayable error. Never pass raw Git or repository data to this exception."""


def _safe(function):
    @wraps(function)
    def run(*args, **kwargs):
        try:
            return function(*args, **kwargs)
        except DeliveryError:
            raise
        except (OSError, ValueError, TypeError, LookupError, AttributeError, RuntimeError, OverflowError):
            raise DeliveryError("请检查本地项目、稿件和远端已归档的文件，再重新预览。") from None
    return run


def _target(value):
    if (not isinstance(value, str) or not _TARGET.fullmatch(value) or "--" in value
            or value.lower() == _UPSTREAM):
        raise DeliveryError("只允许个人 Fork，格式为 reader/curiosity-press。禁止向上游或其他仓库发送。")
    return value.lower()


def _verify_fork(target):
    """Public metadata only. Git authentication never passes through this request."""
    conn = HTTPSConnection("api.github.com", timeout=10)
    try:
        conn.request("GET", "/repos/" + target,
                     headers={"User-Agent": "Curiosity-Press", "Accept": "application/vnd.github+json"})
        with conn.getresponse() as response:
            if response.status != 200:
                raise ValueError
            data = json.loads(response.read(256 * 1024))
        allowed = (data["full_name"].lower() == target and data["fork"] is True
                   and data["source"]["full_name"].lower() == _UPSTREAM
                   and data["owner"]["type"] == "User" and data["default_branch"] == "main"
                   and data["private"] is False and data["archived"] is False)
    except (OSError, HTTPException, ValueError, KeyError, TypeError, AttributeError, RecursionError):
        raise DeliveryError("无法通过 GitHub API 确认个人 Fork。请检查仓库公开状态、名称、网络和请求限额。") from None
    finally:
        conn.close()
    if not allowed:
        raise DeliveryError("目标必须是来自 Curiosity Press、默认分支为 main 的个人公开 Fork。")


def _environment():
    env = {k: v for k, v in os.environ.items() if k in {
        "PATH", "HOME", "USERPROFILE", "SystemRoot", "SYSTEMROOT", "TMP", "TEMP", "USER",
        "APPDATA", "LOCALAPPDATA", "XDG_CONFIG_HOME", "SSH_AUTH_SOCK", "LANG"}}
    env.update(GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="Never", SSH_ASKPASS_REQUIRE="never",
               GIT_ALLOW_PROTOCOL="https:ssh", GIT_SSH_COMMAND="ssh -F /dev/null -o BatchMode=yes "
               "-o StrictHostKeyChecking=yes -o ConnectTimeout=10")
    return env


def _git(root, *args, data=b"", timeout=35):
    # Run Git exclusively inside a fresh repository. Do not forward its output
    # to the browser. Credential helper errors can include private information.
    cmd = ["git", "-c", "core.hooksPath=" + str(root / "hooks"),
           "-c", "http.followRedirects=false", "-c", "http.sslVerify=true",
           "-c", "push.followTags=false", "-c", "commit.gpgsign=false",
           "-c", "user.name=Curiosity Press", "-c", "user.email=editor@press.example.org", *args]
    try:
        job = subprocess.run(cmd, cwd=root, input=data, capture_output=True, timeout=timeout,
                             env=_environment())
    except (OSError, subprocess.TimeoutExpired):
        raise DeliveryError("Git 未安装或操作超时。发送后超时请重新检查远端版本。") from None
    if job.returncode:
        raise DeliveryError("Git 操作失败。检查已有凭证、网络、main 分支保护和远端更新，重新生成计划。")
    return job.stdout


def _transport(repo, root, target):
    config = repo / ".git" / "config"
    if config.is_file() and not config.is_symlink() and not config.parent.is_symlink():
        urls = _git(root, "config", "--no-includes", "--file", str(config), "--list", "-z")
        ssh = {f"remote.origin.url\n{scheme}{target}{suffix}".encode()
               for scheme in ("git@github.com:", "ssh://git@github.com/") for suffix in ("", ".git")}
        if any(row.lower() in ssh for row in urls.split(b"\0")):
            return "ssh"
    return "https"


def _remote(target, transport):
    return ("git@github.com:" if transport == "ssh" else "https://github.com/") + target + ".git"


def _sha(data):
    value = data.strip().decode("ascii")
    if not _SHA.fullmatch(value):
        raise DeliveryError("无法核对 Git 版本。")
    return value


def _fetch(root, url):
    _git(root, "init", "--bare", "--quiet", "--template=", "--object-format=sha1", ".")
    _git(root, "remote", "add", "origin", url)
    for option in ((), ("--push",)):
        if _git(root, "remote", "get-url", *option, "--all", "origin").splitlines() != [url.encode()]:
            raise DeliveryError("Git 配置改写了目标地址。已停止发送。")
    _git(root, "fetch", "--depth=1", "--no-tags", "--no-recurse-submodules", "origin", _MAIN)
    return _sha(_git(root, "rev-parse", "--verify", "FETCH_HEAD^{commit}"))


def _runtime(name):
    return (name == _WORKFLOW or name.startswith(("curiosity/", "themes/", "modules/"))
            and name.endswith((".py", ".css", ".js", ".json")))


def _tree(root, base, repo):
    tree = {}
    for entry in _git(root, "ls-tree", "-rz", base).split(b"\0"):
        if not entry:
            continue
        header, raw = entry.split(b"\t", 1)
        mode, _, oid = header.split()
        name = raw.decode("utf-8")
        if _runtime(name) or name in ("paper.json", "press.json", "issues", _APPROVAL) or name.startswith("issues/"):
            if mode not in (b"100644", b"100755") or name == "issues":
                raise DeliveryError("拒绝仓库中的链接或非普通文件。")
            tree[name] = _sha(oid)
    paths = {_WORKFLOW}
    for folder in ("curiosity", "themes", "modules"):
        directory = repo / folder
        if not directory.is_dir() or directory.is_symlink():
            raise DeliveryError("请从完整的本地 Curiosity Press 项目发送。")
        for file in directory.rglob("*"):
            name = file.relative_to(repo).as_posix()
            if _runtime(name):
                paths.add(name)
    if "curiosity/press.py" not in paths or paths != {name for name in tree if _runtime(name)}:
        raise DeliveryError("请先同步个人 Fork 和本地项目的引擎、主题、模块及发布流程。")
    for name in paths:
        path = repo / name
        if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(repo):
            raise DeliveryError("发布所需的本地文件缺失或不安全。")
        body = path.read_bytes()
        oid = hashlib.sha1(b"blob %d\0" % len(body) + body).hexdigest()
        if tree[name] != oid:
            raise DeliveryError("个人 Fork 与本地的引擎、主题、模块或 press.yml 不一致。请先同步。")
    return tree


def _encode(obj):
    data = (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()
    if len(data) > press.MAX_BYTES:
        raise DeliveryError("单个归档文件超过 8 MiB。")
    return data


def _blob(root, oid):
    if int(_git(root, "cat-file", "-s", oid)) > press.MAX_BYTES:
        raise DeliveryError("远端稿件超过 8 MiB。")
    return press.decode(_git(root, "cat-file", "blob", oid))


def _changes(root, tree, files):
    changed = {}
    for name, oid in tree.items():
        if name.startswith("issues/") and name.endswith(".json") and name not in files:
            raise DeliveryError("本地缺少远端期次，请先同步存档。")
    for name, body in files.items():
        if name in tree:
            old = _blob(root, tree[name])
            if _encode(old) == body:
                continue
            if name.startswith("issues/"):
                raise DeliveryError("已有同日期稿件，拒绝覆盖历史。")
            if name == "press.json":
                # Preserve any pending upload which the fork has not archived yet.
                pending = old.get("issue") if isinstance(old, dict) else None
                if not isinstance(pending, dict) or _encode(pending) != files.get(
                        "issues/" + str(pending.get("date")) + ".json"):
                    raise DeliveryError("远端有尚未同步的 press.json，请先核对投稿。")
        changed[name] = body
    return changed


def _prepare(root, repo, target, paper, editions):
    target = _target(target)
    repo = repo.resolve(strict=True)
    if not editions:
        raise DeliveryError("没有已确认的期次。")
    if paper.get("baseUrl") != f"https://{target.split('/')[0]}.github.io/curiosity-press/":
        raise DeliveryError("报纸根地址必须与个人 Fork 的默认 Pages 地址完全一致，包含结尾斜杠。")
    stamp = fingerprint(press.compile_site(paper, editions))
    files = {"paper.json": _encode(paper)}
    for issue in sorted(editions, key=lambda item: item["date"]):
        files[f"issues/{issue['date']}.json"] = _encode(issue)
    latest = max(editions, key=lambda item: item["date"])
    files["press.json"] = _encode(dict(paper=paper, issue=latest))
    files[_APPROVAL] = _encode(dict(date=latest["date"], count=len(latest["articles"]), sha256=stamp))
    digest = hashlib.sha256()
    for name, data in files.items():
        digest.update(name.encode() + b"\0" + hashlib.sha256(data).digest())
    transport = _transport(repo, root, target)
    _verify_fork(target)
    base = _fetch(root, _remote(target, transport))
    changed = _changes(root, _tree(root, base, repo), files)
    result = dict(target=target, base=base, files=sorted(changed), latest=latest["date"],
                  dates=sorted(Path(name).stem for name in changed if name.startswith("issues/")),
                  sha256=stamp, packetSha256=digest.hexdigest(), unchanged=not changed, transport=transport)
    return result, changed


@_safe
def plan(repo: Path, target: str, paper: dict, editions: list[dict]) -> dict:
    """Network read only. Show this entire plan before obtaining confirmation."""
    with TemporaryDirectory() as directory:
        return _prepare(Path(directory), repo, target, paper, editions)[0]


def _commit(root, base, changes):
    _git(root, "read-tree", base)
    for name, body in changes.items():
        oid = _sha(_git(root, "hash-object", "-w", "--stdin", data=body))
        _git(root, "update-index", "--add", "--cacheinfo", "100644," + oid + "," + name)
    tree = _sha(_git(root, "write-tree"))
    head = _sha(_git(root, "commit-tree", tree, "-p", base, "-m", "Publish reviewed edition"))
    diff = _git(root, "diff-tree", "--no-commit-id", "--name-only", "--no-renames", "-r", "-z", base, head)
    if sorted(diff.decode().rstrip("\0").split("\0")) != sorted(changes):
        raise DeliveryError("待推送文件与已确认清单不符。")
    return head


def _tip(root):
    return _sha(_git(root, "ls-remote", "--exit-code", "origin", _MAIN).split(b"\t", 1)[0])


@_safe
def send(repo: Path, target: str, paper: dict, editions: list[dict], plan: dict) -> str:
    """Only after user confirmation. No force, no deletion, no local checkout edits."""
    with TemporaryDirectory() as directory:
        root = Path(directory)
        current, changes = _prepare(root, repo, target, paper, editions)
        base = current["base"]
        if current != plan:
            # A successful push can be followed by a lost response. Only accept
            # the same packet on the immediate successor, never rebase or push.
            if (not changes and _SHA.fullmatch(plan.get("base", ""))
                    and all(plan.get(k) == current[k] for k in ("target", "sha256", "packetSha256", "transport"))):
                header = _git(root, "cat-file", "commit", base).split(b"\n\n", 1)[0]
                if re.findall(rb"^parent (\w+)$", header, re.M) == [plan["base"].encode()]:
                    return base
            raise DeliveryError("远端、稿件或发送计划有变化。请重新预览并确认。")
        if not changes:
            return base
        head = _commit(root, base, changes)
        _verify_fork(current["target"])
        if _tip(root) != base:
            raise DeliveryError("远端 main 已更新。请重新生成计划。")
        # The server-advertised tip must still match even after the above check.
        # Git's normal fast-forward push then guards the server-side ref update.
        hook = root / "hooks" / "pre-push"
        hook.parent.mkdir(exist_ok=True)
        hook.write_text("#!/bin/sh\nread -r localref new remote old || exit 1\n"
                        f'test "$new:$remote:$old" = "{head}:{_MAIN}:{base}"\n', encoding="ascii")
        hook.chmod(0o700)
        try:
            _git(root, "push", "--no-recurse-submodules", "origin", head + ":" + _MAIN)
        except DeliveryError:
            if _tip(root) == head:
                return head
            raise
        if _tip(root) != head:
            raise DeliveryError("推送结果无法确认，请检查个人 Fork 当前版本。")
        return head
