"""HTTP server for beta v2 dashboard."""

import json
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import threading


def start_web_server(
    host: str,
    port: int,
    html_path: Path,
    state: dict,
    lock: threading.Lock,
    debug: bool,
) -> None:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args) -> None:
            return

        def _send_json(self, payload: dict, status: int = 200) -> None:
            data = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _send_file(self, path: Path, content_type: str) -> None:
            if not path.exists():
                self.send_error(404, "file not found")
                return
            data = path.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:
            if self.path in ("/", "/index.html"):
                self._send_file(html_path, "text/html; charset=utf-8")
                return
            if self.path == "/beta_v2.css":
                css_path = html_path.with_name("beta_v2.css")
                self._send_file(css_path, "text/css; charset=utf-8")
                return
            if self.path == "/beta_v2.js":
                js_path = html_path.with_name("beta_v2.js")
                self._send_file(js_path, "application/javascript; charset=utf-8")
                return
            if self.path == "/api/state":
                with lock:
                    payload = state.get("payload")
                    last_log = state.get("last_api_log", 0.0)
                    now = time.time()
                    if debug and (now - last_log) >= 2.0:
                        state["last_api_log"] = now
                        print(
                            f"[beta-v2][api] /api/state payload={'ok' if payload else 'none'}",
                            file=sys.stderr,
                        )
                if payload is None:
                    self._send_json({"error": "no_data"})
                else:
                    self._send_json(payload)
                return
            self.send_error(404, "not found")

    server = ThreadingHTTPServer((host, port), Handler)
    server.serve_forever()
