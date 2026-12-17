"""Loopback-only review desk and draft-only CLI for the reader's own Agent."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
import json
from pathlib import Path
import re
import secrets
import sqlite3
import sys
import threading
import webbrowser
from zipfile import BadZipFile, ZipFile

from . import press
from .messages import english, localize_state
from .i18n import LANGUAGES
from .assignment import assignment
from .room import Problem, Room, ROOT, pack, require

ERRORS = (OSError, ValueError, LookupError, TypeError, AttributeError, OverflowError,
          RecursionError, sqlite3.Error, BadZipFile)


def message(exc):
    if isinstance(exc, Problem):
        return str(exc)
    if isinstance(exc, sqlite3.Error):
        return "本机编辑部忙或暂不可用，请稍后刷新。"
    return "无法完成操作。请检查设置、稿件格式、公开网址和文件权限。"


class ReaderDesk(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(12)

    def log_message(self, *args):
        pass

    def respond(self, data, kind="application/json", code=200, download=None):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        policy = "default-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'; "
        if self.path == "/":
            policy += "style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'"
        else:
            policy += "style-src 'self' 'unsafe-inline'; script-src 'self'"
        self.send_header("Content-Security-Policy", policy)
        if download:
            self.send_header("Content-Disposition", 'attachment; filename="'+download+'"')
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, value, code=200):
        if self.headers.get("Accept-Language", "").lower().startswith("en"):
            value = localize_state(value)
        self.respond(pack(value).encode(), code=code)

    def permitted(self):
        # Scope every URL, including assets and downloads, to this one launch.
        # Cookies would also be sent to unrelated services on other loopback ports.
        token, slash, rest = self.path[1:].partition("/")
        if (self.headers.get("Host") != self.server.host or not slash or
                not secrets.compare_digest(token.encode(), self.server.token.encode())):
            return False
        self.path = "/" + rest
        return True

    def do_GET(self):
        if not self.permitted():
            return self.send_json({"error": "请使用本机编辑部启动时提供的地址。"}, 403)
        if self.path in ("/?lang=en", "/?lang=zh-CN"):
            self.path = "/"
        room = self.server.room
        try:
            if self.path == "/":
                return self.respond((ROOT / "newsroom.html").read_bytes(), "text/html; charset=utf-8")
            if self.path == "/api/state" and self.headers.get("X-Press-Desk") == "1":
                return self.send_json(room.state())
            if self.path == "/backup.json":
                return self.respond(pack(room.backup()).encode(), download="curiosity-room-private.json")
            if self.path == "/site.zip":
                return self.respond(room.artifact("site"), "application/zip", download="newspaper.zip")
            packet = re.fullmatch(r"/edition/([a-f0-9]{64})/press\.json", self.path)
            if packet:
                return self.respond(room.public_packet(packet.group(1)), download="press.json")
            match = re.fullmatch(r"/(proof|site)/([a-f0-9]{64})/([A-Za-z0-9_./-]+)", self.path)
            if match:
                kind, digest, name = match.groups()
                with ZipFile(BytesIO(room.artifact(kind, digest))) as archive:
                    data = archive.read(name)
                types = {".html": "text/html", ".css": "text/css", ".js": "text/javascript",
                         ".xml": "application/xml"}
                return self.respond(data, types[Path(name).suffix]+"; charset=utf-8")
            return self.send_json({"error": "没有找到对应页面。"}, 404)
        except ERRORS as exc:
            return self.send_json({"error": message(exc)}, 404)

    def do_POST(self):
        if (not self.permitted() or self.headers.get("Origin") != "http://"+self.server.host or
                self.headers.get("X-Press-Desk") != "1" or not self.path.startswith("/api/") or
                self.headers.get_content_type() != "application/json"):
            return self.send_json({"error": "请从本机编辑部提交。"}, 403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            require(0 < size <= press.MAX_BYTES, "单次请求不能超过 8 MiB。")
            body = press.decode(self.rfile.read(size))
            if self.path == "/api/reading":
                return self.send_json(self.server.room.reading(body))
            if self.path == "/api/note":
                return self.send_json(self.server.room.annotate(body))
            result = self.server.room.change(self.path[5:], body)
            self.send_json(result)
        except ERRORS as exc:
            self.send_json({"error": message(exc)}, 409 if isinstance(exc, Problem) else 400)


def server(room, port=0):
    http = ThreadingHTTPServer(("127.0.0.1", port), ReaderDesk)
    http.room = room
    http.host = f"127.0.0.1:{http.server_port}"
    http.token = secrets.token_urlsafe(24)
    http.start = "/" + http.token + "/"
    return http


def serve(room, port, launch, lang=None):
    translate = english if lang == "en" else str
    room.load()
    stop = threading.Event()

    def scheduler():
        while not stop.is_set():
            try:
                room.tick()
            except ERRORS as exc:
                print(translate("本机备稿检查暂停。"), translate(message(exc)), file=sys.stderr, flush=True)
            stop.wait(30)

    with server(room, port) as http:
        url = "http://"+http.host+http.start
        if lang:
            url += "?lang=" + lang
        print(translate("私人编辑部 · 仅本机访问，请勿分享启动链接。按 Ctrl+C 关闭。"), url, sep="\n", flush=True)
        threading.Thread(target=scheduler, daemon=True).start()
        if launch:
            webbrowser.open(url)
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            stop.set()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--home", type=Path, default=Path.home() / ".curiosity-press" / "room")
    parser.add_argument("--github", default="", metavar="OWNER/curiosity-press")
    parser.add_argument("--open", action="store_true")
    parser.add_argument("--lang", choices=LANGUAGES, help="Language of the local interface and status messages")
    parser.add_argument("--port", type=int, default=0)
    commands = parser.add_subparsers(dest="action")
    for action in ("serve", "brief", "status"):
        commands.add_parser(action)
    for action in ("init", "restore", "submit"):
        cmd = commands.add_parser(action)
        cmd.add_argument("file", type=Path)
        if action == "submit":
            cmd.add_argument("--version", type=int, required=True)
    args = parser.parse_args(argv)
    try:
        room = Room(args.home, args.github)
        if args.action in (None, "serve"):
            serve(room, args.port, args.open, args.lang)
            return 0
        if args.action == "restore":
            require(not args.file.is_symlink() and args.file.stat().st_size <= 128*1024*1024,
                    "请选择本地私人备份，最大 128 MiB。")
            from .config import _unique
            room.restore(json.loads(args.file.read_text("utf-8"), object_pairs_hook=_unique))
        elif args.action == "init":
            room.change("settings", {"version": 0, "profile": press.read(args.file)})
        elif args.action == "submit":
            task = assignment(room)
            require(task["version"] == args.version and task["canPrepare"],
                    "当前没有可提交的委托，或版本已变更。请重新领取。")
            packet = press.read(args.file)
            require(isinstance(packet, dict) and set(packet) == {"issue", "coverage"},
                    "只接收 issue 和 coverage 两个字段。")
            room.change("submit", dict(packet, version=args.version))
        output = assignment(room)
        if args.action != "brief":
            output.pop("prompt", None)
        if args.lang == "en":
            output = localize_state(output)
        print(pack(output))
        return 0
    except ERRORS as exc:
        print(english(message(exc)) if args.lang == "en" else message(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
