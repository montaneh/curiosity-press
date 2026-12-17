"""Loopback-only preview. No directory listing or access to working files."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from io import BytesIO
import json
from pathlib import Path
import secrets
from zipfile import ZipFile, ZIP_DEFLATED

from .press import decode, from_packet, MAX_BYTES

DESK = Path(__file__).resolve().parents[1] / "desk.html"


class Editor(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(10)

    def log_message(self, *args):
        pass

    def _local(self):
        return self.headers.get("Host") in {f"{name}:{self.server.server_port}"
                                            for name in ("127.0.0.1", "localhost")}

    def _send(self, data, kind="application/json", code=200):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if not self._local():
            return self.send_error(403)
        if self.path in {root + suffix for root in ("/", "/desk.html")
                        for suffix in ("", "?lang=en", "?lang=zh-CN")}:
            return self._send(DESK.read_bytes(), "text/html; charset=utf-8")
        prefix, files = getattr(self.server, "preview", ("", {}))
        key = self.path.removeprefix(prefix)
        if files and self.path.startswith(prefix):
            if key == "newspaper.zip":
                buf = BytesIO()
                with ZipFile(buf, "w", ZIP_DEFLATED) as site:
                    for name, content in files.items():
                        site.writestr(name, content)
                return self._send(buf.getvalue(), "application/zip")
            if key in files:
                types = {".html": "text/html", ".xml": "application/xml", ".css": "text/css",
                         ".js": "text/javascript"}
                return self._send(files[key], types[Path(key).suffix] + "; charset=utf-8")
        self.send_error(404)

    def do_POST(self):
        if (not self._local() or self.path != "/preview"
                or self.headers.get("Origin") != "http://" + self.headers["Host"]
                or self.headers.get_content_type() != "application/json"):
            return self.send_error(403)
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= MAX_BYTES:
                raise ValueError("request must be 1 byte to 8 MiB")
            files = from_packet(decode(self.rfile.read(size)))
            prefix = "/preview/" + secrets.token_hex(16) + "/"
            self.server.preview = prefix, files
            self._send(json.dumps({"url": prefix + "index.html"}).encode())
        except (ValueError, RecursionError, OSError) as exc:
            self._send(json.dumps({"error": str(exc)}).encode(), code=400)


def serve(port):
    with HTTPServer(("127.0.0.1", port), Editor) as server:
        print(f"http://127.0.0.1:{server.server_port}/  ·  Ctrl+C to close", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
