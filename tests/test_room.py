"""Private desk regressions. All source material and clocks are synthetic."""
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from datetime import datetime, timedelta
from http.client import HTTPConnection
from io import BytesIO, StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from curiosity import briefing, newsroom, press
from curiosity.assignment import assignment
from curiosity.room import Problem, Room, example, pack, read_archive, source_report


class PrivateRoom(unittest.TestCase):
    def setUp(self):
        home = TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.root = Path(home.name)
        self.now = datetime(2026, 12, 16, 9)
        self.profile, self.earlier, self.issue = example(self.now)
        self.room = self.open()
        self.coverage = ["checked"]*len(self.profile["sources"])
        self.report = source_report(self.profile, self.coverage)

    def open(self, name="desk", target=""):
        return Room(self.root/name, target, clock=lambda: self.now)

    def act(self, action, **fields):
        return self.room.change(action, dict(version=self.room.load()["version"], **fields))

    def init(self, mode="agent"):
        self.profile["mode"] = mode
        if mode != "agent":
            for source in self.profile["sources"]:
                source["format"] = "rss"
        return self.act("settings", profile=self.profile)

    def submit(self):
        return self.act("submit", issue=self.issue, coverage=self.coverage)["draft"]

    def packet_get(self, digest, room=None, token="session"):
        """Exercise the real HTTP handler via an in-memory request, without a listener."""
        server = SimpleNamespace(room=room or self.room, token="session", host="127.0.0.1:8765")
        request = Mock()
        path = f"/{token}/edition/{digest}/press.json"
        request.makefile.return_value = BytesIO(
            f"GET {path} HTTP/1.0\r\nHost: {server.host}\r\n\r\n".encode("ascii"))
        response = BytesIO()
        request.sendall.side_effect = response.write
        newsroom.ReaderDesk(request, ("127.0.0.1", 50000), server)
        headers, body = response.getvalue().split(b"\r\n\r\n", 1)
        code = int(headers.split()[1])
        if code == 200:
            self.assertIn(b"Content-Type: application/json", headers)
            self.assertIn(b'Content-Disposition: attachment; filename="press.json"', headers)
            self.assertIn(b"Cache-Control: no-store", headers)
        return code, body

    def assert_packet_refused(self, digest, room=None):
        with self.assertRaises(Problem):
            (room or self.room).public_packet(digest)
        status, body = self.packet_get(digest, room)
        self.assertIn(status, (403, 404))
        self.assertNotIn(b'"articles"', body)

    def test_public_packet_requires_current_local_approval_and_session(self):
        self.assert_packet_refused("0" * 64)
        self.init()
        draft = self.submit()
        self.assert_packet_refused(draft["receipt"]["sha256"])
        current = self.act("approve", digest=draft["digest"])["receipt"]["sha256"]
        self.assert_packet_refused("f" * 64)
        self.assert_packet_refused(draft["digest"])
        self.assertEqual(self.packet_get(current, token="different-session")[0], 403)
        self.assertEqual(self.packet_get(current)[0], 200)
        bound = self.open("bound", target="reader/curiosity-press")
        bound.restore(self.room.backup())
        self.assert_packet_refused(bound.state()["receipt"]["sha256"], bound)
        demo = self.open("demo")
        demo_draft = demo.change("demo", {"version": 0})["draft"]
        s = demo.change("approve", {"version": 1, "digest": demo_draft["digest"]})
        self.assert_packet_refused(s["receipt"]["sha256"], demo)

    def test_public_packet_freezes_settings_and_restores_two_dates_for_pages(self):
        self.init()
        first = deepcopy(dict(paper=self.profile["paper"], issue=self.issue))
        approved = self.act("approve", digest=self.submit()["digest"])
        old = approved["receipt"]["sha256"]
        raw = self.open().public_packet(old)
        self.assertIsInstance(raw, bytes)
        self.assertEqual(press.decode(raw), first)
        self.assertEqual(self.packet_get(old), (200, raw))
        self.room.annotate(dict(url=self.issue["articles"][0]["url"], previous="", note="PRIVATE NOTES"))
        self.profile.update(interests="PRIVATE INTERESTS", rules="PRIVATE RULES")
        self.profile["paper"]["name"] = "第二期新报头"
        self.init()
        self.assertEqual(self.open().public_packet(old), raw)
        self.now += timedelta(days=1)
        day = self.now.date().isoformat()
        followup = dict(self.earlier["articles"][0], date=day, title="天亮以后的灯塔")
        self.issue = dict(date=day, articles=[followup])
        pending = self.submit()
        self.assertEqual(self.packet_get(old), (200, raw))
        self.assert_packet_refused(pending["receipt"]["sha256"])
        second = self.act("approve", digest=pending["digest"])["receipt"]["sha256"]
        self.assertNotEqual(old, second)
        self.assert_packet_refused(old)
        self.assertEqual(self.act("verify")["status"], "verified")
        code, updated = self.packet_get(second)
        self.assertEqual(code, 200)
        self.assertEqual(updated, self.open().public_packet(second))
        self.assertEqual(press.decode(updated), dict(paper=self.profile["paper"], issue=self.issue))

        fork = self.root / "synthetic-pages"
        fork.mkdir()
        for count, (data, mark) in enumerate(((raw, old), (updated, second)), 1):
            for private in (b"PRIVATE", b'"coverage"', b'"reports"', b'"history"', b'"notes"'):
                self.assertNotIn(private, data)
            packet = fork / "press.json"
            packet.write_bytes(data)
            self.assertTrue(press.ingest(fork, press.read(packet)))
            self.assertFalse(press.ingest(fork, press.read(packet)))
            editions = list(press.archive(fork))
            self.assertEqual(len(editions), count)
            self.assertEqual(editions[0], first["issue"])
            files = press.compile_site(press.read(fork / "paper.json"), editions)
            self.assertEqual(press.fingerprint(files), mark)
            press.write_site(self.root / f"build-{count}", files)
            self.assertNotIn(b"PRIVATE", b"".join(files.values()))
        self.assertEqual(files, read_archive(self.room.artifact("site")))

    def test_demo_proof_survives_restart_and_becomes_exact_local_site(self):
        s = self.act("demo")
        self.assertEqual(len(s["history"]), 1)
        d = s["draft"]
        proof = self.open().artifact("proof", d["digest"])
        self.assertIn(b"index.html", proof)
        self.assertFalse(assignment(self.room)["canPrepare"])
        self.assertEqual(self.act("approve", digest=d["digest"])["status"], "released")
        self.assertEqual(proof, self.open().artifact("site"))
        self.assertEqual(self.act("verify")["status"], "verified")
        self.assertEqual(len(self.open().state()["history"]), 2)
        self.assertIsNone(self.act("resetDemo")["profile"])
        with self.assertRaises(Problem):
            self.room.artifact("site")

    def test_stale_draft_edit_and_stale_approval_are_rejected(self):
        self.init()
        old = self.submit()
        self.issue["articles"].reverse()
        changed = self.act("revise", digest=old["digest"], issue=self.issue)["draft"]
        self.assertNotEqual(old["digest"], changed["digest"])
        with self.assertRaises(Problem):
            self.act("approve", digest=old["digest"])
        with self.assertRaises(Problem):
            self.open().change("approve", dict(version=old["revision"], digest=changed["digest"]))
        with self.assertRaises(Problem):
            self.room.artifact("proof", old["digest"])
        self.assertFalse(self.room.state()["history"])
        self.assertIsNone(self.act("discard", digest=changed["digest"])["draft"])

    def test_recompile_changed_design_or_corrupt_preview_cannot_be_approved(self):
        self.init()
        d = self.submit()
        files = read_archive(self.room.artifact("proof"))
        files["style.css"] += b" "
        with patch.object(press, "compile_site", return_value=files), self.assertRaises(Problem):
            self.act("approve", digest=d["digest"])
        from curiosity.room import archive_bytes
        with self.room.connect() as db:
            db.execute("UPDATE sites SET data=?", (archive_bytes(files),))
        db.close()
        with self.assertRaises(Problem):
            self.act("approve", digest=d["digest"])
        self.assertFalse(self.room.state()["history"])

    def test_revision_is_requested_explicitly_and_relocks(self):
        self.init()
        self.assertTrue(assignment(self.room)["canPrepare"])
        d = self.submit()
        self.assertNotIn("prompt", assignment(self.room))
        with self.assertRaises(Problem):
            self.submit()
        feedback = "删掉最后一篇"
        s = self.act("request", digest=d["digest"], feedback=feedback)
        self.assertFalse(s["draft"]["ready"])
        self.assertIn(feedback, assignment(self.open())["prompt"])
        with self.assertRaises(Problem):
            self.act("approve", digest=d["digest"])
        restored = self.open("restore").restore(self.room.backup())
        self.assertFalse(restored["draft"]["ready"])
        self.issue["articles"].pop()
        revision = self.submit()
        self.assertTrue(revision["ready"])
        self.assertFalse(assignment(self.room)["canPrepare"])
        with self.assertRaises(Problem):
            self.act("approve", digest=d["digest"])
        self.assertEqual(self.act("approve", digest=revision["digest"])["history"][0]["count"], 2)

    def test_cancel_feedback_does_not_authorize_late_replacement(self):
        self.init()
        d = self.submit()
        self.act("request", digest=d["digest"], feedback="改标题")
        self.act("request", digest=d["digest"], feedback="")
        with self.assertRaises(Problem):
            self.submit()
        with self.assertRaises(ValueError):
            self.act("request", digest=d["digest"], feedback="token: dummy")
        self.assertTrue(self.room.state()["draft"]["ready"])

    def test_approval_expires_and_empty_returns_stop_new_assignments(self):
        self.init()
        d = self.submit()
        self.now += timedelta(days=1)
        self.assertFalse(self.room.state()["draft"]["ready"])
        with self.assertRaises(Problem):
            self.act("approve", digest=d["digest"])
        self.act("discard", digest=d["digest"])
        self.assertTrue(assignment(self.room)["canPrepare"])
        self.issue = dict(date=self.now.date().isoformat(), articles=[])
        self.assertIsNone(self.submit())
        self.assertFalse(assignment(self.room)["canPrepare"])
        self.assertFalse(self.room.state()["history"])

    def test_only_sources_reported_as_checked_can_be_used(self):
        self.init()
        for statuses in ([], ["checked"], ["checked", "failed", "skipped"], ["other"]*3):
            self.coverage = statuses
            with self.assertRaises(Problem):
                self.submit()
        self.issue["articles"] = self.issue["articles"][:1]
        self.coverage = ["checked", "failed", "skipped"]
        self.issue["articles"][0]["url"] = "https://different.example.org/report"
        draft = self.submit()
        self.assertIn("域名不同", pack(draft["warnings"]))
        release = self.act("approve", digest=draft["digest"])
        self.assertEqual([r["status"] for r in release["history"][0]["report"]], self.coverage)

    def test_archive_notes_survive_backup_but_never_enter_brief_or_download(self):
        self.init()
        d = self.submit()
        self.act("approve", digest=d["digest"])
        url = self.issue["articles"][0]["url"]
        note = "在桥上记下钟声的私人想法"
        body = dict(url=url, previous="", note=note)
        before = self.room.state()["version"]
        self.room.annotate(body)
        self.assertEqual(before, self.room.state()["version"])
        with self.assertRaises(Problem):
            self.open().annotate(body)
        with self.assertRaises(Problem):
            self.room.annotate(dict(body, url="https://unknown.example.org/"))
        other = self.open("restore")
        recovered = other.restore(self.room.backup())
        self.assertFalse(recovered["enabled"])
        self.assertEqual(recovered["history"], self.room.state()["history"])
        with self.assertRaises(Problem):
            other.restore(self.room.backup())
        self.assertEqual(other.reading(dict(query="桥上 钟声", noted=True))["items"][0]["note"], note)
        self.now += timedelta(days=1)
        self.assertNotIn(note, assignment(other)["prompt"])
        public = b"".join(read_archive(other.artifact("site")).values())
        for forbidden in (note, self.profile["rules"], self.profile["interests"], "coverage"):
            self.assertNotIn(forbidden.encode(), public)
        other.annotate(dict(url=url, previous=note, note=""))
        self.assertEqual(other.reading(dict(noted=True))["count"], 0)

    def test_reject_duplicate_across_dates_then_warn_of_new_story_on_same_topic(self):
        self.init()
        self.act("approve", digest=self.submit()["digest"])
        with self.assertRaises(Problem):
            self.submit()
        self.now += timedelta(days=1)
        self.issue["date"] = self.now.date().isoformat()
        self.issue["articles"] = self.issue["articles"][:1]
        with self.assertRaises(Problem):
            self.submit()
        self.issue["articles"][0]["url"] += "/followup"
        self.assertTrue(any("相似" in w or "相近" in w for w in self.submit()["warnings"]))

    @patch("curiosity.briefing.collect")
    def test_timer_opt_in_once_and_no_publish(self, collect):
        collect.return_value = self.issue, self.report
        self.init("excerpt")
        self.room.tick()
        self.act("enable", enabled=True)
        self.now = self.now.replace(hour=8, minute=29)
        self.room.tick()
        collect.assert_not_called()
        self.now += timedelta(minutes=1)
        self.open().tick()
        self.room.tick()
        collect.assert_called_once()
        self.assertEqual(self.room.state()["status"], "pending")
        self.assertFalse(self.room.state()["history"])
        self.act("discard", digest=self.room.state()["draft"]["digest"])
        self.room.tick()
        collect.assert_called_once()

    @patch("curiosity.briefing.collect")
    def test_no_new_sources_or_failed_collection_is_not_repeated(self, collect):
        self.init("ai")
        self.act("enable", enabled=True)
        collect.side_effect = [(None, self.report), briefing.CollectionError("请检查服务", self.report)]
        for _ in range(2):
            self.room.tick()
            self.open().tick()
            self.now += timedelta(days=1)
        self.assertEqual(collect.call_count, 2)
        self.assertEqual(self.room.state()["job"], "请检查服务")
        self.assertIsNone(self.room.state()["draft"])
        self.init("ai")
        self.assertFalse(self.open().state()["enabled"])

    def test_upstream_refused_and_sample_cannot_be_sent(self):
        with self.assertRaises(Problem):
            self.open(target="montaneh/curiosity-press")
        target = "reader/curiosity-press"
        self.act("settings", profile=self.profile, target=target)
        self.assertEqual(self.open().target, target)
        with patch("curiosity.delivery.plan") as plan:
            draft = self.submit()
            self.assertFalse(draft["ready"])
            with self.assertRaises(Problem):
                self.act("approve", digest=draft["digest"])
            plan.assert_not_called()
        with self.assertRaises(Problem):
            self.open(target="elsewhere/curiosity-press").load()

    def test_agent_cli_has_no_approval_and_rejects_wrong_revision_or_time(self):
        def run(*args, code=0):
            output = StringIO()
            with redirect_stdout(output), redirect_stderr(StringIO()):
                self.assertEqual(newsroom.main(["--home", str(self.room.home), *args]), code)
            return json.loads(output.getvalue()) if not code else None
        file = self.root/"packet.json"
        press.save(file, dict(issue=self.issue, coverage=self.coverage))
        self.init()
        with patch.object(newsroom, "Room", return_value=self.room):
            self.now = self.now.replace(hour=7)
            self.assertFalse(run("brief")["canPrepare"])
            run("submit", str(file), "--version", "1", code=1)
            self.now = self.now.replace(hour=9)
            brief = run("brief")
            self.assertTrue(brief["canPrepare"])
            self.assertNotIn("prompt", run("status"))
            run("submit", str(file), "--version", "0", code=1)
            result = run("submit", str(file), "--version", str(brief["version"]))
            self.assertEqual(result["status"], "pending")
            self.assertNotIn(self.profile["rules"], pack(result))
            self.assertNotIn("prompt", run("brief"))
            with self.assertRaises(SystemExit):
                run("approve")

    def test_loopback_host_origin_session_and_preview(self):
        with newsroom.server(self.room) as http:
            thread = Thread(target=http.serve_forever, args=(0.025,), daemon=True)
            thread.start()
            try:
                def request(path, data=None, raw=False, **headers):
                    conn = HTTPConnection(http.host, timeout=2)
                    h = {"X-Press-Desk": "1", "Origin": "http://"+http.host, "Content-Type": "application/json"}
                    h.update(headers)
                    try:
                        conn.request("GET" if data is None else "POST", ("/" if raw else http.start)+path,
                                     None if data is None else pack(data).encode(), h)
                        response = conn.getresponse()
                        self.assertEqual(response.getheader("Referrer-Policy"), "no-referrer")
                        return response.status, response.read()
                    finally:
                        conn.close()
                self.assertEqual(request("")[0], 200)
                self.assertEqual(request("api/state", raw=True)[0], 403)
                self.assertEqual(request("api/state", Host="other.example.org")[0], 403)
                self.assertEqual(request("api/demo", {"version": 0}, Origin="https://other.example.org")[0], 403)
                code, data = request("api/demo", {"version": 0})
                self.assertEqual(code, 200)
                d = json.loads(data)["draft"]
                self.assertEqual(request(d["preview"][1:])[0], 200)
                self.assertEqual(request("api/demo", {"version": 0})[0], 409)
                self.assertEqual(request("backup.json")[0], 200)
                self.assertEqual(request("site.zip")[0], 200)
                self.assertEqual(request("../room.sqlite3")[0], 404)
                self.assertEqual(request("api/approve", {"version": 1,"digest":"other"})[0], 409)
            finally:
                http.shutdown()
                thread.join()
