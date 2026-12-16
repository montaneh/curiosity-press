"""Offline fork delivery. All git processes are confined to throwaway repositories."""
from copy import deepcopy
from datetime import datetime
from http.client import HTTPException
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from curiosity import delivery, press, publication, room
from curiosity.assignment import assignment

ROOT = Path(__file__).resolve().parents[1]
TARGET = "reader/curiosity-press"


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.repo = self.root / "checkout"
        self.remote = self.root / "personal.git"
        self.repo.mkdir()
        self.env = dict(PATH=os.environ["PATH"], HOME=tmp.name, GIT_CONFIG_NOSYSTEM="1",
                        GIT_CONFIG_GLOBAL=os.devnull, GIT_ALLOW_PROTOCOL="file",
                        GIT_TERMINAL_PROMPT="0", GIT_AUTHOR_NAME="Test", GIT_COMMITTER_NAME="Test",
                        GIT_AUTHOR_EMAIL="test@example.org", GIT_COMMITTER_EMAIL="test@example.org")
        self.mock(delivery, "_environment", return_value=self.env)
        self.mock(delivery, "_remote", return_value=str(self.remote))
        self.api = self.mock(delivery, "HTTPSConnection")
        self.mock(__import__("socket"), "getaddrinfo", side_effect=AssertionError("no network"))
        self.metadata = {"full_name": TARGET, "owner": {"type": "User"}, "private": False, "archived": False,
                         "default_branch": "main", "fork": True, "source": {"full_name": delivery._UPSTREAM}}
        self.response = self.api.return_value.getresponse.return_value.__enter__.return_value
        self.response.status = 200
        self.response.read.side_effect = lambda limit: json.dumps(self.metadata).encode()
        self.git(self.root, "init", "--bare", "-b", "main", str(self.remote))
        self.git(self.repo, "init", "-b", "main")
        for folder in ("curiosity", "themes", "modules"):
            shutil.copytree(ROOT / folder, self.repo / folder, ignore=shutil.ignore_patterns("__pycache__"))
        flow = self.repo / delivery._WORKFLOW
        flow.parent.mkdir(parents=True)
        shutil.copyfile(ROOT / delivery._WORKFLOW, flow)
        self.git(self.repo, "add", "curiosity", "themes", "modules", delivery._WORKFLOW)
        self.advance()
        packet = press.read(ROOT / "examples/press.json")
        self.paper, self.editions = packet["paper"], [packet["issue"]]
        self.paper["baseUrl"] = "https://reader.github.io/curiosity-press/"

    def mock(self, obj, name, **kw):
        patcher = patch.object(obj, name, **kw)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def git(self, root, *args):
        self.assertTrue(root.is_relative_to(self.root))
        return subprocess.check_output(["git", *args], cwd=root, env=self.env,
                                       stderr=subprocess.PIPE).decode().strip()

    def advance(self):
        self.git(self.repo, "commit", "--allow-empty", "-m", "Synthetic")
        self.git(self.repo, "push", str(self.remote), "main")

    def plan(self, target=TARGET):
        return delivery.plan(self.repo, target, self.paper, self.editions)

    def send(self, plan):
        return delivery.send(self.repo, TARGET, self.paper, self.editions, plan)

    def test_first_next_and_retry_leave_checkout_untouched(self):
        (self.repo / "private.txt").write_bytes(b"do not send")
        self.git(self.repo, "add", "private.txt")
        original = self.git(self.repo, "rev-parse", "HEAD"), self.git(self.repo, "write-tree")
        plan = self.plan()
        self.assertEqual(plan["files"], [".press-approval.json", "issues/2026-12-16.json", "paper.json", "press.json"])
        self.assertEqual(plan["base"], original[0])
        first = self.send(json.loads(json.dumps(plan)))
        self.assertEqual(self.git(self.remote, "rev-parse", "main"), first)
        approval = json.loads(self.git(self.remote, "show", "main:.press-approval.json"))
        expected = press.fingerprint(press.compile_site(self.paper, self.editions))
        self.assertEqual(plan["sha256"], expected)
        self.assertEqual(approval, dict(date="2026-12-16", count=3, sha256=expected))
        again = self.plan()
        self.assertTrue(again["unchanged"])
        self.assertEqual(self.send(again), first)
        later = deepcopy(self.editions[0])
        later["date"] = "2026-12-20"
        for row in later["articles"]:
            row["url"] += "-new"
        self.editions.append(later)
        next_plan = self.plan()
        self.assertEqual(next_plan["files"], [".press-approval.json", "issues/2026-12-20.json", "press.json"])
        second = self.send(next_plan)
        self.assertNotEqual(first, second)
        self.assertEqual(self.git(self.remote, "rev-parse", "main^"), first)
        self.assertNotIn("private.txt", self.git(self.remote, "ls-tree", "--name-only", "main"))
        self.assertEqual(original, (self.git(self.repo, "rev-parse", "HEAD"), self.git(self.repo, "write-tree")))
        self.assertEqual(self.send(next_plan), second)
        self.editions.pop(0)
        with self.assertRaisesRegex(delivery.DeliveryError, "缺少远端期次"):
            self.plan()

    def test_check_target_before_network(self):
        for target in ["MoNTaneH/Curiosity-Press", "a/b", "montaneh/martini-daily", "reader/../curiosity-press",
                       " reader/curiosity-press", "reader/curiosity-press\n", "reader%2f/curiosity-press",
                       "user@github.com/curiosity-press", "https://github.com/" + TARGET, "ı/curiosity-press"]:
            with self.subTest(target=target), self.assertRaises(delivery.DeliveryError):
                self.plan(target)
        self.api.assert_not_called()

    def test_github_refusals_and_redaction(self):
        self.response.status = 403
        with self.assertRaisesRegex(delivery.DeliveryError, "GitHub API"):
            self.plan()
        self.response.status = 200
        for override in [dict(fork=False), dict(archived=True), dict(private=True), dict(default_branch="topic"),
                         dict(source={"full_name": "other/curiosity-press"}), dict(owner={"type": "Organization"})]:
            with patch.dict(self.metadata, override), self.assertRaises(delivery.DeliveryError):
                self.plan()
        self.response.read.side_effect = OSError("do not echo server text")
        with self.assertRaises(delivery.DeliveryError) as exc:
            self.plan()
        self.assertNotIn("server text", str(exc.exception))

    def test_pages_target_must_match(self):
        self.paper["baseUrl"] = "https://reader.example.org/curiosity-press/"
        with self.assertRaisesRegex(delivery.DeliveryError, "Pages"):
            self.plan()
        self.api.assert_not_called()

    def test_reject_changed_history_and_unapproved_new_content(self):
        plan = self.plan()
        self.editions[0]["articles"][0]["title"] = "Changed title"
        with self.assertRaisesRegex(delivery.DeliveryError, "计划"):
            self.send(plan)
        self.send(self.plan())
        self.editions[0]["articles"][0]["title"] = "Changed again"
        with self.assertRaisesRegex(delivery.DeliveryError, "同日期"):
            self.plan()

    def test_reject_changed_remote(self):
        plan = self.plan()
        self.advance()
        with self.assertRaisesRegex(delivery.DeliveryError, "计划"):
            self.send(plan)
        self.assertEqual(self.git(self.remote, "rev-parse", "main"), self.git(self.repo, "rev-parse", "HEAD"))

    def test_local_runtime_mismatch(self):
        for name in ["curiosity/render.py", "themes/folio.css", "modules/spotlight.json", delivery._WORKFLOW]:
            path = self.repo / name
            saved = path.read_bytes()
            path.write_bytes(saved + b" ")
            with self.assertRaises(delivery.DeliveryError):
                self.plan()
            path.write_bytes(saved)

    def test_explicit_ssh_target_only(self):
        self.git(self.repo, "remote", "add", "origin", "git@github.com:reader/curiosity-press.git")
        self.assertEqual(self.plan()["transport"], "ssh")
        self.git(self.repo, "remote", "set-url", "origin", "git@example.org:reader/curiosity-press.git")
        self.assertEqual(self.plan()["transport"], "https")

    def prepare_room(self):
        today = datetime(2026, 12, 16, 8, 45)
        profile, _, issue = room.example(today)
        profile["interests"] = "PRIVATE EDITORIAL NOTE"
        self.mock(room, "ROOT", new=self.repo)
        self.mock(room.quality, "_link_kind", return_value=None)  # reserved example URLs only
        self.inbox = room.Room(self.root / "private", TARGET, clock=lambda: today)
        self.change("settings", profile=profile)
        state = self.change("submit", issue=issue, coverage=["checked"] * len(profile["sources"]))
        self.assertEqual(state["status"], "pending")
        draft = state["draft"]
        self.assertTrue(draft["ready"], draft["warnings"])
        self.assertEqual(draft["plan"]["base"], self.git(self.remote, "rev-parse", "main"))
        self.assertEqual(draft["receipt"]["sha256"], draft["plan"]["sha256"])
        return draft

    def change(self, action, **fields):
        return self.inbox.change(action, dict(version=self.inbox.load()["version"], **fields))

    def build_approved(self, draft=None):
        if draft is None:
            draft = self.prepare_room()
        frozen = room.read_archive(self.inbox.artifact("proof", draft["digest"]))
        state = self.change("approve", digest=draft["digest"])
        self.assertEqual(state["status"], "sent", state["job"])
        release = self.inbox.load()["release"]
        self.assertEqual(release["commit"], self.git(self.remote, "rev-parse", "main"))
        self.assertEqual(draft["receipt"], release["receipt"])
        deployed = self.root / ("runner-" + draft["issue"]["date"])
        self.git(self.root, "clone", "--no-local", str(self.remote), str(deployed))
        packet = press.read(deployed / "press.json")
        self.assertFalse(press.ingest(deployed, packet))
        files = press.compile_site(press.read(deployed / "paper.json"), press.archive(deployed),
                                   self.paper["baseUrl"].rstrip("/"))
        self.assertEqual(files, frozen)
        self.assertEqual(room.read_archive(self.inbox.artifact("site")), files)
        self.assertNotIn(b"PRIVATE EDITORIAL NOTE", b"".join(files.values()))
        self.assertNotIn("PRIVATE EDITORIAL NOTE", json.dumps(packet))
        self.assertEqual(press.read(deployed / ".press-approval.json"), draft["receipt"])
        output = deployed / "out"
        press.write_site(output, files)
        return deployed, output, files, draft

    def test_bind_once_then_review_two_daily_agent_editions_at_one_address(self):
        profile, first, second = room.example(datetime(2026, 12, 16))
        profile["interests"] = "PRIVATE EDITORIAL NOTE"
        self.mock(room, "ROOT", new=self.repo)
        self.mock(room.quality, "_link_kind", return_value=None)  # fictional sources in this isolated Git fixture
        home = self.root / "private"
        now = datetime(2026, 12, 15, 8)
        self.inbox = room.Room(home, clock=lambda: now)
        self.change("settings", profile=profile, target=TARGET)
        base = self.paper["baseUrl"]
        original = None
        for issue in (first, second):
            # Restart without specifying a target or re-importing a previous issue.
            now = datetime.fromisoformat(issue["date"] + "T08:29")
            self.inbox = room.Room(home, clock=lambda: now)
            self.assertEqual(self.inbox.state()["target"], TARGET)
            self.assertFalse(assignment(self.inbox)["canPrepare"])
            now = now.replace(minute=30)
            task = assignment(self.inbox)
            self.assertTrue(task["canPrepare"])
            if original is not None:
                self.assertIn(first["articles"][0]["url"], task["prompt"])
            head = self.git(self.remote, "rev-parse", "main")
            state = self.inbox.change("submit", {
                "version": task["version"], "issue": issue, "coverage": ["checked"] * len(profile["sources"])
            })
            self.assertEqual(state["status"], "pending")
            self.assertFalse(assignment(self.inbox)["canPrepare"])
            self.assertEqual(self.git(self.remote, "rev-parse", "main"), head)
            self.assertTrue(state["draft"]["ready"], state["draft"]["warnings"])
            runner, output, files, draft = self.build_approved(state["draft"])
            self.assertEqual(self.git(self.remote, "rev-parse", "main^"), head)
            self.assertEqual(press.read(runner / "paper.json")["baseUrl"], base)
            self.assertIn(issue["articles"][0]["title"], files["index.html"].decode())
            if original is None:
                original = (runner / "issues" / (first["date"] + ".json")).read_bytes()
            else:
                self.assertEqual((runner / "issues" / (first["date"] + ".json")).read_bytes(), original)
                for edition in (first, second):
                    path = "issues/" + edition["date"] + "/index.html"
                    self.assertIn(path, files["archive/index.html"].decode())
                    self.assertIn(edition["articles"][0]["title"], files[path].decode())
            publication.seal(runner, output)
            served = {base + name.removesuffix("index.html"): body for name, body in files.items()}
            served[base + "edition-check.json"] = (output / "edition-check.json").read_bytes()
            with patch.object(publication.automation, "_request", side_effect=lambda url, **kw: served[url]):
                verified = self.change("verify")
            self.assertEqual(verified["status"], "verified")
            self.assertEqual(verified["history"][0]["date"], draft["issue"]["date"])
        self.assertEqual([x["date"] for x in verified["history"]], [second["date"], first["date"]])

    def test_room_checks_the_remote_public_copy_and_retries_without_push(self):
        runner, output, files, draft = self.build_approved()
        publication.seal(runner, output)
        self.assertEqual(press.read(output / "edition-check.json"), draft["receipt"])
        base = self.paper["baseUrl"]
        served = {base + name.removesuffix("index.html"): body for name, body in files.items()}
        served[base + "edition-check.json"] = (output / "edition-check.json").read_bytes()
        head = self.git(self.remote, "rev-parse", "main")
        with patch.object(publication.automation, "_request") as request:
            for failure in [OSError("temporary interruption"), HTTPException("bad gateway")]:
                request.side_effect = failure
                self.assertEqual(self.change("verify")["status"], "sent")
            request.side_effect = lambda url, **kw: served[url]
            edition = base + "issues/" + draft["issue"]["date"] + "/"
            pages = [base, edition] + [k for k in served if k.startswith(base + "articles/")]
            for url in pages + [base + name for name in ("rss.xml", "atom.xml", "sitemap.xml",
                                                          "style.css", "reader.js", "edition-check.json")]:
                with self.subTest(url=url), patch.dict(served, {url: b"{}"}):
                    state = self.change("verify")
                    self.assertEqual(state["status"], "sent", url)
                    self.assertIn("未通过", state["job"])
            request.reset_mock()
            self.assertEqual(self.change("verify")["status"], "verified")
            contacted = {call.args[0] for call in request.call_args_list}
            self.assertTrue(set(pages) <= contacted <= set(served))
            with patch.dict(served, {base: b"changed after verification"}):
                self.assertEqual(self.change("verify")["status"], "sent")
            self.assertEqual(self.change("verify")["status"], "verified")
        self.assertEqual(self.git(self.remote, "rev-parse", "main"), head)

    def test_room_seal_rejects_mutated_site_or_approval(self):
        runner, output, files, draft = self.build_approved()
        for name in files:
            with self.subTest(name=name):
                path = output / name
                path.write_bytes(files[name] + b" ")
                with self.assertRaises(ValueError):
                    publication.seal(runner, output)
                self.assertFalse((output / "edition-check.json").exists())
                path.write_bytes(files[name])
        for key, value in (("date", "2026-12-10"), ("count", 1), ("sha256", "0" * 64)):
            path = runner / ".press-approval.json"
            press.save(path, dict(draft["receipt"], **{key: value}), replace=True)
            with self.assertRaises(ValueError):
                publication.seal(runner, output)
            self.assertFalse((output / "edition-check.json").exists())
        press.save(path, draft["receipt"], replace=True)
        packet = press.read(runner / "press.json")
        packet["issue"]["articles"][0]["title"] = "Swapped after confirmation"
        press.save(runner / "press.json", packet, replace=True)
        with self.assertRaises(ValueError):
            publication.seal(runner, output)

    def test_room_changed_remote_requires_reapproval(self):
        first = self.prepare_room()
        self.advance()
        new_base = self.git(self.remote, "rev-parse", "main")
        self.assertEqual(self.change("approve", digest=first["digest"])["status"], "unsent")
        self.assertEqual(self.change("retry")["status"], "unsent")
        self.assertEqual(self.git(self.remote, "rev-parse", "main"), new_base)
        revised = self.change("replan")["draft"]
        self.assertEqual(revised["receipt"], first["receipt"])
        self.assertEqual(revised["plan"]["base"], new_base)
        with self.assertRaises(room.Problem):
            self.change("approve", digest=first["digest"])
        self.assertEqual(self.change("approve", digest=revised["digest"])["status"], "sent")
        self.assertEqual(self.git(self.remote, "rev-parse", "main^"), new_base)
        self.assertEqual(len(self.inbox.load()["history"]), 1)

    def test_room_retry_after_lost_push_acknowledgement(self):
        draft = self.prepare_room()
        send = delivery.send

        def interrupted(*args):
            send(*args)
            raise delivery.DeliveryError("Simulated lost response")

        with patch.object(delivery, "send", side_effect=interrupted):
            state = self.change("approve", digest=draft["digest"])
        self.assertEqual(state["status"], "unsent")
        head = self.git(self.remote, "rev-parse", "main")
        self.assertNotEqual(head, draft["plan"]["base"])
        self.assertEqual(self.change("retry")["status"], "sent")
        self.assertEqual(self.inbox.load()["release"]["commit"], head)
        self.assertEqual(self.git(self.remote, "rev-parse", "main"), head)
        with self.assertRaises(room.Problem):
            self.change("retry")

    def test_room_tampered_proof_never_sent(self):
        draft = self.prepare_room()
        tampered = room.archive_bytes({"index.html": b"Changed"})
        with self.inbox.edit(self.inbox.load()["version"]) as (db, _):
            db.execute("UPDATE sites SET data=? WHERE id='proof'", (tampered,))
        with self.assertRaisesRegex(room.Problem, "预览与定稿"):
            self.change("approve", digest=draft["digest"])
        self.assertFalse(self.inbox.load()["history"])
        self.assertEqual(self.git(self.remote, "rev-parse", "main"), draft["plan"]["base"])
