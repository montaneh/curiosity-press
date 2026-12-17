"""A local editor's inbox. Collection, approval and delivery are distinct operations."""
from contextlib import closing, contextmanager
from datetime import datetime, timedelta
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sqlite3
import time
from urllib.parse import urlsplit
from zipfile import ZipFile, ZIP_DEFLATED

from . import briefing, press, quality
from .assignment import delegation
from .messages import english
from .i18n import language
from .config import _shape
from .render import article_path
from .site import fingerprint

ROOT = Path(__file__).resolve().parents[1]


class Problem(ValueError):
    """Only these messages may be displayed to the reader."""


def require(ok, message):
    if not ok:
        raise Problem(message)


def pack(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def signature(value):
    return sha256(pack(value).encode()).hexdigest()


def owner_url(target):
    require(re.fullmatch(r"[a-z0-9][a-z0-9-]{0,38}/curiosity-press", target)
            and not target.startswith("montaneh/") and "--" not in target and "-/" not in target,
            "请用个人副本 owner/curiosity-press，不能使用上游仓库。")
    return "https://" + target.replace("/", ".github.io/") + "/"


def initial():
    return dict(version=0, profile=None, draft=None, history=[], demo=False, enabled=False,
                job="", lastDay="", coverage=None, release=None, target="", notes={}, reports={})


def archive_bytes(files):
    buf = BytesIO()
    with ZipFile(buf, "w", ZIP_DEFLATED) as z:
        for filename, body in files.items():
            z.writestr(filename, body)
    return buf.getvalue()


def read_archive(blob):
    with ZipFile(BytesIO(blob)) as z:
        return {k: z.read(k) for k in z.namelist()}


def receipt(issues, files):
    issue = issues[-1]
    return dict(date=issue["date"], count=len(issue["articles"]), sha256=fingerprint(files))


def source_report(profile, statuses):
    sources = profile["sources"]
    require(isinstance(statuses, list) and len(statuses) == len(sources) and
            all(s in ("checked", "failed", "skipped") for s in statuses),
            "请按来源顺序报告每个入口的已查、受阻或未查状态。")
    return dict(planned=len(statuses), checked=statuses.count("checked"),
                failed=statuses.count("failed"), skipped=statuses.count("skipped"),
                noUpdate=None, feeds=[dict(index=i, status=s) for i, s in enumerate(statuses, 1)])


def example(now, lang="zh-CN"):
    packet = press.read(ROOT / "examples" / ("press-en.json" if lang == "en" else "press.json"))
    issue = packet["issue"]
    for a in issue["articles"]:
        a["date"] = now.date().isoformat()
    issue["date"] = now.date().isoformat()
    first = dict(issue["articles"][0], title="天亮之前，灯塔的影子有多长？",
                 url="https://station.example.org/shadow", date=(now.date()-timedelta(days=1)).isoformat(),
                 summary="在堤岸同一块砖上做记号，记录清晨灯塔的影子经过砖缝的时间。",
                 whyRead="试着把同一个位置的观察重复几天，看看哪些细节可以用来辨认季节。")
    first.pop("note", None)
    sources = [dict(name=a["source"], url=a["sourceUrl"], section=a["section"], format="manual")
               for a in issue["articles"]]
    profile = dict(interests="海边的城市与人的日常生活", rules="保留可以亲自观察的细节，区分观察与推测。",
                   mode="agent", paper=packet["paper"], schedule="daily", time="08:30",
                   sources=sources, maxItems=10)
    if lang == "en":
        for obj, fields in ((first, ("title", "summary", "whyRead")), (profile, ("interests", "rules"))):
            for key in fields:
                obj[key] = english(obj[key])
    return profile, dict(date=first["date"], articles=[first]), issue


class Room:
    """One active issue and one explicit publisher per database. SQLite coordinates Agent and UI."""
    def __init__(self, home, target="", clock=datetime.now):
        self.home, self.target, self.clock = Path(home), target.lower(), clock
        if self.target:
            owner_url(self.target)
        self.db = self.home / "room.sqlite3"
        require(not self.home.is_symlink() and not self.db.is_symlink(), "请使用独立的本地目录。")
        self.home.mkdir(mode=0o700, parents=True, exist_ok=True)
        with closing(self.connect()) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS room(id INTEGER PRIMARY KEY, state TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS sites(id TEXT PRIMARY KEY, digest TEXT, data BLOB)")
            db.execute("INSERT OR IGNORE INTO room VALUES(1,?)", (pack(initial()),))
            if not self.target:
                self.target = json.loads(db.execute("SELECT state FROM room WHERE id=1").fetchone()[0])["target"]
                if self.target:
                    owner_url(self.target)
        self.db.chmod(0o600)

    def connect(self):
        return sqlite3.connect(self.db, timeout=5)

    def read(self, db):
        state = json.loads(db.execute("SELECT state FROM room WHERE id=1").fetchone()[0])
        if state["profile"]:
            require(state["target"] == self.target,
                    "这个编辑部绑定了其他发布目标。请按原方式启动，或指定新的 --home。")
        return state

    @contextmanager
    def edit(self, version):
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            s = self.read(db)
            require(type(version) is int and version == s["version"], "稿件或设置已变更，请刷新后重新核对。")
            yield db, s
            s["version"] = version + 1
            db.execute("UPDATE room SET state=? WHERE id=1", (pack(s),))

    def load(self):
        with closing(self.connect()) as db:
            return self.read(db)

    def artifact(self, kind, digest=None):
        with closing(self.connect()) as db:
            self.read(db)
            record = db.execute("SELECT digest,data FROM sites WHERE id=?", (kind,)).fetchone()
            require(record and (digest is None or record[0] == digest), "当前版本已更新，请重新打开。")
            return record[1]

    def public_packet(self, digest):
        """Export one local edition for a manual upload. Never include draft or profile fields."""
        s = self.load()
        last = s["release"]
        require(not self.target and not s["demo"] and last and s["history"],
                "只有在本机归档的正式报纸可以下载单期定稿。")
        require(last["receipt"]["sha256"] == digest, "最新一期已经改变，请刷新并核对日期。")
        # A new profile or an ongoing revision must not change an earlier sign-off.
        packet = dict(paper=last["paper"], issue=s["history"][-1])
        require(last["receipt"] == receipt(s["history"], press.compile_site(last["paper"], s["history"])),
                "归档版本与当前构建不一致，请核对原版网站。")
        body = (pack(packet) + "\n").encode()
        require(len(body) <= press.MAX_BYTES, "本期超过单个稿件大小限制，请使用网站 ZIP。")
        return body

    def state(self):
        s = self.load()
        today = self.clock().date().isoformat()
        p, draft, last = s["profile"], s["draft"], s["release"]
        site = "/site/" + last["receipt"]["sha256"] + "/" if last else ""
        if draft:
            draft["ready"] = draft["ready"] and not draft.get("feedback")
            valid = draft.get("renewed", draft["issue"]["date"]) == today
            draft["ready"] = draft["ready"] and valid
            if not valid:
                draft["warnings"].insert(0, "这份待审稿已经过期。请另存后撤稿，再准备今天的稿件。")
        history = [dict(date=i["date"], count=len(i["articles"]), report=s["reports"].get(i["date"]),
                        url=site+"issues/"+i["date"]+"/index.html")
                   for i in reversed(s["history"])]
        prompt = ""
        if p and not draft and not s["demo"] and (not history or history[0]["date"] < today):
            prompt = briefing.agent_prompt(p, today, s["history"])
        return dict(version=s["version"], today=today, profile=p, enabled=s["enabled"], demo=s["demo"],
                    attempted=s["lastDay"] == today,
                    target=self.target, history=history, draft=draft, coverage=s["coverage"], job=s["job"],
                    status="pending" if draft else (last["status"] if last else "idle"),
                    delegation=delegation(p) if p and not s["demo"] else "",
                    site=site+"index.html" if site else "", prompt=prompt,
                    receipt=last["receipt"] if last else None)

    def backup(self):
        s = self.load()
        return dict(format="curiosity-press-room-1", profile=s["profile"], history=s["history"],
                    reports=s["reports"], notes=s["notes"],
                    draft=s["draft"] and not s["draft"].get("renewed") and
                    dict(issue=s["draft"]["issue"], coverage=s["draft"]["coverage"],
                         feedback=s["draft"].get("feedback", "")),
                    lastPaper=s["release"] and s["release"]["paper"], demo=s["demo"])

    def reading(self, request):
        """Search private notes and published writing only. Never include these notes in an AI brief."""
        s = self.load()
        query, start = request.get("query", ""), request.get("start", 0)
        require(isinstance(query, str) and len(query) <= 300 and type(start) is int and start >= 0,
                "请输入简短的检索词。")
        words = query.casefold().split()
        items, count = [], 0
        for issue in reversed(s["history"]):
            for row in issue["articles"]:
                note = s["notes"].get(row["url"], "")
                if request.get("noted") and not note:
                    continue
                if words:
                    corpus = (issue["date"] + " " + pack(row) + " " + note).casefold()
                    if not all(word in corpus for word in words):
                        continue
                if start <= count < start + 12:
                    path = "/site/" + s["release"]["receipt"]["sha256"] + "/" + article_path(row)
                    items.append(dict(title=row["title"], source=row["source"], date=issue["date"],
                                      url=row["url"], link=path+"index.html", note=note))
                count += 1
        return dict(items=items, count=count)

    def annotate(self, request):
        url, old, note = request["url"], request["previous"], request["note"]
        require(isinstance(note, str) and len(note) <= 5000, "每篇私人笔记最多 5000 字。")
        briefing._check_text(note)
        # Compare the specific note, not the editorial revision. Taking notes should
        # neither invalidate a running assignment nor change a frozen proof.
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            s = self.read(db)
            require(any(a["url"] == url for issue in s["history"] for a in issue["articles"]),
                    "仅可对已归档的文章写笔记。")
            require(s["notes"].get(url, "") == old, "笔记已在其他窗口更新，请先复制文字再重新检索。")
            if note.strip():
                s["notes"][url] = note
            else:
                s["notes"].pop(url, None)
            db.execute("UPDATE room SET state=? WHERE id=1", (pack(s),))
        return dict(saved=True)

    def configure(self, s, profile, target=""):
        # A model can suggest settings, never a publishing destination or network permission.
        briefing.validate(profile)
        if target:
            require(not self.target and not s["profile"] and isinstance(target, str),
                    "只可在初次设置时绑定个人 Fork。")
            owner_url(target.lower())
            self.target = target.lower()
        if self.target:
            profile["paper"]["baseUrl"] = owner_url(self.target)
        s.update(profile=profile, target=self.target, enabled=False, lastDay="", coverage=None,
                 job="已保存偏好。自动联网备稿保持关闭。")

    def restore(self, backup):
        require(not self.target or not backup["demo"], "虚构示范仅能在本机恢复。")
        with self.edit(0) as (db, s):
            require(backup["format"] == "curiosity-press-room-1" and not s["profile"], "请使用空编辑部恢复。")
            self.configure(s, backup["profile"])
            s["demo"] = bool(backup["demo"])
            if backup["history"]:
                issues = backup["history"]
                require([i["date"] for i in issues] == sorted(i["date"] for i in issues), "往期日期顺序错误。")
                for issue in issues:
                    briefing.check_material(issue)
                self.local_site(db, s, backup["lastPaper"], issues)
                urls = {a["url"] for i in issues for a in i["articles"]}
                days = {i["date"] for i in issues}
                for url, note in backup.get("notes", {}).items():
                    require(url in urls and isinstance(note, str) and len(note) <= 5000, "备份中的笔记格式错误。")
                    briefing._check_text(note)
                    s["notes"][url] = note
                for day, rows in backup.get("reports", {}).items():
                    require(day in days and isinstance(rows, list) and 1 <= len(rows) <= 12 and
                            all(isinstance(row["name"], str) and len(row["name"]) <= 120 and
                                row["status"] in ("checked", "skipped", "failed") for row in rows),
                            "备份中的覆盖记录格式错误。")
                    s["reports"][day] = [dict(name=r["name"], status=r["status"]) for r in rows]
            if backup["draft"] and not self.target:
                d = backup["draft"]
                report = source_report(s["profile"], [f["status"] for f in d["coverage"]["feeds"]])
                self.prepare(db, s, d["issue"], report, restoring=True)
                if d.get("feedback"):
                    require(isinstance(d["feedback"], str) and len(d["feedback"]) <= 3000, "改稿意见格式错误。")
                    briefing._check_text(d["feedback"])
                    s["draft"]["feedback"] = d["feedback"]
            s["job"] = ("已恢复个人档案和设置，需重新交稿。自动备稿已关闭。" if self.target else
                        "已恢复本机备份。请重新核对待审稿，自动备稿已关闭。")
        return self.state()

    def local_site(self, db, s, paper, issues):
        files = press.compile_site(paper, issues)
        check = receipt(issues, files)
        db.execute("INSERT OR REPLACE INTO sites VALUES('site',?,?)", (check["sha256"], archive_bytes(files)))
        s.update(history=issues, release=dict(receipt=check, paper=paper, status="released", plan=None))

    def prepare(self, db, s, issue, report, restoring=False, renewal=False):
        p = s["profile"]
        today = self.clock().date().isoformat()
        _shape(issue, "date articles", "issue")
        day, articles = issue["date"], issue["articles"]
        require(renewal or restoring or day == today, "只能提交本机今天的待审稿。")
        require(renewal or not s["history"] or day > s["history"][-1]["date"], "该日期已归档，不能重复出刊。")
        require(isinstance(articles, list) and len(articles) <= p["maxItems"], "请检查本期文章数量上限。")
        s.update(coverage=report, lastDay=day)
        if not articles:
            require(not s["draft"], "请保留至少一篇文章或主动撤稿。")
            s["job"] = "没有可靠新稿，未创建期次。"
            return
        require(report["checked"] > 0, "本期没有已核对的来源。")
        allowed = {(src["name"], src["section"]) for src, status in zip(p["sources"], report["feeds"])
                   if status["status"] == "checked"}
        require(all((a["source"], a["section"]) in allowed for a in articles),
                "入选文章须对应已查的来源名称和栏目，请核对来源报告。")
        briefing.check_material(issue)
        packet = dict(paper=p["paper"], issue=issue)
        report_q = quality.audit(packet, s["history"], lang="zh-CN")
        errors = [f["hint"] for f in report_q["findings"] if f["level"] == "error"]
        require(not errors, " ".join(dict.fromkeys(errors)))
        history = s["history"] if renewal else s["history"] + [issue]
        try:
            files = press.compile_site(p["paper"], history)
        except ValueError:
            raise Problem("稿件与已出版的原文链接重复，或无法生成完整网站。请检查历史和稿件。") from None
        warnings = list(dict.fromkeys((f"第 {f['article']} 篇 · " if f.get("article") else "") + f["hint"]
                                      for f in report_q["findings"]
                                      if not s["demo"] or f["code"] != "example_url"))
        if s["demo"]:
            warnings.append("示范文章和域名均为虚构，原文入口仅展示位置。")
        def host(url):
            return urlsplit(url).hostname.removeprefix("www.")
        for index, article in enumerate(articles, 1):
            hosts = {host(src["url"]) for src, status in zip(p["sources"], report["feeds"])
                     if status["status"] == "checked" and src["name"] == article["source"]
                     and src["section"] == article["section"]}
            if any(host(article[field]) not in hosts for field in ("sourceUrl", "url")):
                warnings.append(f"第 {index} 篇 · 原文或来源主页与选定入口域名不同，请核对转载和原始出处。")
        ready, plan = True, None
        if self.target:
            from . import delivery
            if any(f["code"] in ("example_url", "not_public") for f in report_q["findings"]):
                ready = False
                warnings.insert(0, "公开发布前请替换示例或非公开网址。")
            else:
                try:
                    plan = delivery.plan(ROOT, self.target, p["paper"], history)
                    if any(date != day for date in plan["dates"]):
                        ready = False
                        warnings.insert(0, "本机有尚未在该副本公开的历史期次。为避免连同往期一起发布，已暂停。")
                except delivery.DeliveryError as exc:
                    ready = False
                    warnings.insert(0, str(exc)+" 请修正后重新保存待审稿。")
        mark = receipt(history, files)
        digest = signature([s["version"]+1, packet, report, mark, plan, self.target])
        db.execute("INSERT OR REPLACE INTO sites VALUES('proof',?,?)", (digest, archive_bytes(files)))
        s["draft"] = dict(issue=issue, coverage=report, digest=digest, revision=s["version"]+1,
                          receipt=mark, warnings=warnings, plan=plan, ready=ready,
                          preview="/proof/"+digest+"/index.html")
        s["job"] = "本期待审，只有确认后才会出刊。"
        if renewal:
            s["draft"]["renewed"] = today
            s["job"] = "请核对新的投递计划。已归档的正文不能改动。"

    def approve(self, db, s):
        draft = s["draft"]
        issue, paper = draft["issue"], s["profile"]["paper"]
        require(not draft.get("feedback"), "请先处理或撤销修订请求。")
        require(draft["ready"] and draft.get("renewed", issue["date"]) == self.clock().date().isoformat(),
                "版本已过期或发布条件未满足，请重新核对。")
        issues = s["history"] if draft.get("renewed") else s["history"] + [issue]
        mark = receipt(issues, press.compile_site(paper, issues))
        check = signature([draft["revision"], dict(paper=paper, issue=issue), draft["coverage"],
                           mark, draft["plan"], self.target])
        require(check == draft["digest"] and mark == draft["receipt"], "内容或版式改变，请重新保存并核对。")
        frozen = db.execute("SELECT data FROM sites WHERE id='proof' AND digest=?", (check,)).fetchone()
        require(frozen and fingerprint(read_archive(frozen[0])) == mark["sha256"], "预览与定稿不一致，已停止。")
        db.execute("DELETE FROM sites WHERE id='site'")
        db.execute("UPDATE sites SET id='site',digest=? WHERE id='proof'", (mark["sha256"],))
        if not draft.get("renewed"):
            s["reports"][issue["date"]] = [
                dict(name=src["name"], status=feed["status"])
                for src, feed in zip(s["profile"]["sources"], draft["coverage"]["feeds"])]
        s.update(history=issues, draft=None, job="已在本机定稿并归档。", release=dict(
            paper=paper, receipt=mark, plan=draft["plan"], approved=self.clock().date().isoformat(),
            status="unsent" if self.target else "released"))

    def send(self, version):
        from . import delivery
        with self.edit(version) as (_, s):
            last = s["release"]
            require(self.target and last and not s["draft"] and last["status"] == "unsent", "没有待重试的定稿。")
            require(last["approved"] == self.clock().date().isoformat(), "发布已跨日，请重新核对发布计划。")
            require(last["receipt"] == receipt(s["history"], press.compile_site(last["paper"], s["history"])),
                    "定稿或渲染器已变更，已停止推送。")
            try:
                commit = delivery.send(ROOT, self.target, last["paper"], s["history"], last["plan"])
            except delivery.DeliveryError as error:
                s["job"] = "已保存定稿，尚未确认推送成功。"+str(error)
            else:
                last.update(status="sent", commit=commit, nextCheck=time.time()+60, attempts=0)
                s["job"] = "已提交到个人副本，等待 Pages 部署，尚未通过线上核验。"

    def verify(self, version):
        from .publication import check_online
        # No database lock is held across remote requests.
        with closing(self.connect()) as db:
            s = self.read(db)
            require(s["version"] == version, "版本已改变，请刷新。")
            last = s["release"]
            require(last and not s["draft"] and last["status"] != "unsent", "没有可核验的版本。")
            mark = last["receipt"]
            frozen = read_archive(db.execute("SELECT data FROM sites WHERE id='site'").fetchone()[0])
            require(fingerprint(frozen) == mark["sha256"], "本机网站与确认时的版本不一致。")
        matched = True
        if self.target:
            try:
                check_online(owner_url(self.target), mark, frozen, s["history"][-1])
            except (ValueError, OSError, LookupError):
                matched = False
        with self.edit(version) as (_, s):
            last = s["release"]
            if not matched:
                if last["status"] != "released":
                    last.update(status="sent", attempts=last.get("attempts", 0)+1, nextCheck=time.time()+180)
                s["job"] = ("本次线上核验未通过。请先检查 GitHub Actions。部署未执行时，可在 main 重新运行"
                            " Curiosity Press，保持 collect 关闭，完成后再核验。没有重新推送。")
                return
            last.update(status="verified")
            s["job"] = ("线上版本、首页、当期正文及订阅" if self.target else "本机网站全部文件") + "已核验。"

    def make_draft(self, db, s, now):
        p = s["profile"]
        require(s["enabled"] and p["mode"] != "agent" and not s["demo"], "请先在设置中授权订阅备稿。")
        require(p["schedule"] == "daily" or now.weekday() == 6, "周报在本机时间周日准备。")
        today = now.date().isoformat()
        require(not s["history"] or today > s["history"][-1]["date"], "今天已经出刊。")
        s["lastDay"] = today
        try:
            issue, report = briefing.collect(p, today, s["history"])
        except briefing.CollectionError as e:
            s.update(job=str(e), coverage=e.coverage)
            return
        if issue is None:
            s.update(job="本次没有符合条件的新稿，未创建期次。", coverage=report)
        else:
            self.prepare(db, s, issue, report)

    def tick(self):
        """No scheduler writes to a public repository. Do not repeat a paid request on an empty result."""
        s, now = self.load(), self.clock()
        if s["draft"] or s["demo"] or not s["profile"]:
            return
        last = s["release"]
        if last and last["status"] == "sent" and last.get("attempts", 0) < 4 and time.time() >= last["nextCheck"]:
            self.verify(s["version"])
            return
        day = now.date().isoformat()
        if (not s["enabled"] or s["lastDay"] == day or (last and last["status"] in ("unsent", "sent"))
                or (s["history"] and day <= s["history"][-1]["date"]) or not briefing.due(s["profile"], now)):
            return
        # Record the attempt durably first. A crash must not cause a request every polling interval.
        with self.edit(s["version"]) as (_, current):
            current.update(lastDay=day, job="已开始备稿。若中断，可手动重试。")
        with self.edit(s["version"]+1) as (db, current):
            try:
                self.make_draft(db, current, now)
            except (ValueError, TypeError, LookupError):
                current["job"] = "稿件校验失败，未发布。请检查来源和规则后重试。"

    def change(self, action, body):
        require(isinstance(body, dict), "请输入有效请求。")
        version = body.get("version")
        if action == "verify":
            self.verify(version)
        elif action == "retry":
            self.send(version)
        else:
            with self.edit(version) as (db, s):
                self.apply(db, s, action, body)
            if action == "approve" and self.target:
                # The immutable local archive survives even if the network drops.
                self.send(version+1)
        return self.state()

    def apply(self, db, s, action, body):
        now = self.clock()
        draft, last = s["draft"], s["release"]
        if action == "demo":
            require(not self.target and not s["profile"], "只有未配置的本机编辑部可以试用。")
            profile, earlier, issue = example(now, language(body))
            self.configure(s, profile)
            s["demo"] = True
            self.local_site(db, s, profile["paper"], [earlier])
            self.prepare(db, s, issue, source_report(profile, ["checked"]*len(profile["sources"])))
        elif action == "resetDemo":
            require(s["demo"] and not self.target, "仅可重置虚构示范。")
            db.execute("DELETE FROM sites")
            s.update(initial())
        elif action == "replan":
            require(self.target and last and last["status"] == "unsent" and not draft, "没有待核对的投递。")
            self.prepare(db, s, s["history"][-1], s["coverage"], renewal=True)
        elif action == "request":
            require(draft and not s["demo"] and not draft.get("renewed") and
                    draft["digest"] == body.get("digest") and draft["issue"]["date"] == now.date().isoformat(),
                    "请核对本期版本。")
            text = body["feedback"]
            require(isinstance(text, str) and len(text) <= 3000, "改稿意见最多 3000 字。")
            briefing._check_text(text)
            draft["feedback"] = text.strip()
            s["job"] = "已在本机记录修订意见，等待助手领取。" if draft["feedback"] else "已撤销修订请求。"
        elif action in ("approve", "revise", "discard"):
            require(draft and draft["digest"] == body.get("digest"), "待审版本已改变，请重新预览。")
            if action == "approve":
                self.approve(db, s)
            elif action == "discard":
                db.execute("DELETE FROM sites WHERE id='proof'")
                s.update(draft=None, job="已撤回待审稿，未改变历史版本。")
            else:
                require(not draft.get("renewed"), "投递重试仅限已确认版本。")
                self.prepare(db, s, body["issue"], draft["coverage"])
        elif action == "enable":
            require(s["profile"] and not s["demo"] and s["profile"]["mode"] != "agent"
                    and type(body["enabled"]) is bool, "此模式不能启动本机订阅。")
            s.update(enabled=body["enabled"], job="已允许本机定时备稿，仍需审稿确认。" if body["enabled"] else "已停止定时备稿。")
        elif action in ("settings", "submit", "collect"):
            revision = action == "submit" and draft and draft.get("feedback")
            require(not s["demo"] and (not draft or revision), "请先处理当前待审稿或退出示范。")
            require(not last or last["status"] not in ("unsent", "sent"), "请先完成上期投递与核验。")
            if action == "settings":
                self.configure(s, body["profile"], body.get("target", ""))
            else:
                require(s["profile"], "请先配置你的编辑部。")
                if action == "submit":
                    self.prepare(db, s, body["issue"], source_report(s["profile"], body["coverage"]))
                else:
                    self.make_draft(db, s, now)
        else:
            raise Problem("不支持此操作。")
