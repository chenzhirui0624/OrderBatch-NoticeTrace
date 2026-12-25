"""Loopback viewer for one local computation and two generated, read-only reports."""

from __future__ import annotations

import json
import sys
import tempfile
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from socketserver import ThreadingMixIn

from planner import ROOT, ob, sample, solve

BODY_LIMIT = 131072


def json_bytes(value):
    return json.dumps(
        value, ensure_ascii=False, allow_nan=False, separators=(",", ":")
    ).encode("utf-8")


class LocalHTTP(ThreadingMixIn, HTTPServer):
    daemon_threads = True
    allow_reuse_address = True
    request_queue_size = 12

    def get_request(self):
        client, addr = super().get_request()
        client.settimeout(10)
        return client, addr

    def handle_error(self, request, client_address):
        if isinstance(
            sys.exc_info()[1], (BrokenPipeError, TimeoutError, ConnectionResetError)
        ):
            return
        super().handle_error(request, client_address)


class Handler(BaseHTTPRequestHandler):
    server_version = "OrderBatch"
    sys_version = ""
    protocol_version = "HTTP/1.0"

    def log_message(self, *args):
        pass

    def reply(self, status, data, mime="application/json; charset=utf-8", report=False):
        if not isinstance(data, bytes):
            data = json_bytes(data)
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        script = "'unsafe-inline'" if report else "'self'"
        csp = (
            "default-src 'none'; script-src "
            + script
            + "; style-src 'self' 'unsafe-inline'; "
            "font-src 'self' data:; img-src 'self' data:; connect-src 'self'; base-uri 'none'; "
            "object-src 'none'; frame-ancestors 'none'; form-action 'none'"
        )
        self.send_header("Content-Security-Policy", csp)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)
        self.close_connection = True

    def allowed(self):
        host = self.headers.get("Host", "").lower()
        origin = self.headers.get("Origin")
        if host not in self.server.allowed or (origin and origin != "http://" + host):
            self.reply(403, {"error": "只允许此电脑上的本地页面访问。"})
            return False
        return True

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        if not self.allowed():
            return
        url = self.path.partition("?")[0]
        if url not in self.server.pages:
            return self.reply(404, {"error": "此路径不可用。"})
        body, mime = self.server.pages[url]
        self.reply(200, body, mime, report=url in ("/trace", "/locate"))

    def do_POST(self):
        if not self.allowed():
            return
        if self.path != "/api/plan":
            return self.reply(404, {"error": "此路径不可用。"})
        if self.headers.get_content_type() != "application/json":
            return self.reply(415, {"error": "请使用 JSON 格式。"})
        if (
            self.headers.get("Transfer-Encoding")
            or len(self.headers.get_all("Content-Length", [])) != 1
        ):
            return self.reply(411, {"error": "请提供请求长度。"})
        try:
            size = int(self.headers["Content-Length"])
            if size < 1 or size > BODY_LIMIT:
                return self.reply(
                    413, {"error": "请求大小须在 1 字节到 128 KiB 之间。"}
                )
            obj = json.loads(self.rfile.read(size).decode("utf-8-sig"))
            data = solve(obj)
        except (UnicodeError, json.JSONDecodeError, RecursionError):
            return self.reply(400, {"error": "无法解析 JSON，请检查标点和文件编码。"})
        except ValueError as exc:
            return self.reply(400, {"error": str(exc)})
        except ArithmeticError as exc:
            return self.reply(500, {"error": str(exc)})
        self.reply(200, data)


def serve(make_news, *, port=8765, open_page=False, container=False):
    address = "0.0.0.0" if container else "127.0.0.1"
    html = "text/html; charset=utf-8"
    js = "application/javascript; charset=utf-8"
    mime_json = "application/json; charset=utf-8"
    with tempfile.TemporaryDirectory(prefix="ob-reports-") as temp:
        dest = Path(temp)
        make_news(dest)
        pages = {
            "/": ((ROOT / "ui/index.html").read_bytes(), html),
            "/style.css": (
                (ROOT / "ui/style.css").read_bytes(),
                "text/css; charset=utf-8",
            ),
            "/app.js": ((ROOT / "ui/app.js").read_bytes(), js),
            "/trace": ((dest / "trace/trace.html").read_bytes(), html),
            "/locate": ((dest / "locate/locate.html").read_bytes(), html),
            "/api/health": (
                json_bytes(
                    {
                        "ready": True,
                        "orderbatch": ob.__version__,
                        "noticetrace": "0.5.0",
                    }
                ),
                mime_json,
            ),
            "/api/samples": (
                json_bytes(
                    {s: sample(s) for s in ["overlap", "threshold", "repeated"]}
                ),
                mime_json,
            ),
            "/favicon.ico": (b"", "image/x-icon"),
        }
    try:
        server = LocalHTTP((address, port), Handler)
    except OSError as exc:
        import errno

        if exc.errno != errno.EADDRINUSE or port != 8765 or container:
            raise
        server = LocalHTTP((address, 0), Handler)
        print("8765 端口正在使用，已换用空闲端口。")
    with server:
        server.pages = pages
        server.allowed = {
            f"{host}:{server.server_port}" for host in ("localhost", "127.0.0.1")
        }
        if server.server_port == 80:
            server.allowed.update({"localhost", "127.0.0.1"})
        url = f"http://127.0.0.1:{server.server_port}/"
        print(
            f"本地页面已就绪  {url}\n运行期间请保持终端开启。按 Control + C 停止。",
            flush=True,
        )
        if open_page and not container:

            def launch():
                try:
                    webbrowser.open_new_tab(url)
                except (webbrowser.Error, OSError):
                    print("请手动打开上方网址。")

            threading.Thread(target=launch, daemon=True).start()
        try:
            server.serve_forever(0.25)
        except KeyboardInterrupt:
            print("\n已停止本地服务。")
