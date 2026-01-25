#!/usr/bin/env python3
"""Serve latest weex.user.js with simple rate limiting."""

import argparse
import time
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import cast
from urllib.parse import urlparse

RATE_LIMIT_SECONDS = 0.2
PRUNE_AFTER_SECONDS = 60


def build_html(message: str) -> bytes:
    return (
        "<!doctype html><html><head><meta charset=\"utf-8\"></head>"
        f"<body>{message}</body></html>"
    ).encode("utf-8")


def build_pre_html(title: str, content: str) -> bytes:
    safe = escape(content)
    return (
        "<!doctype html><html><head><meta charset=\"utf-8\">"
        f"<title>{escape(title)}</title>"
        "<style>"
        "body{font-family:monospace;line-height:1.5;padding:24px;}"
        ".wrap{max-width:960px;margin:0 auto;white-space:pre-wrap;}"
        "</style></head>"
        f"<body><div class=\"wrap\">{safe}</div></body></html>"
    ).encode("utf-8")


class QuietHTTPServer(ThreadingHTTPServer):
    def handle_error(self, request, client_address) -> None:
        # Ignore connection resets to keep logs clean for long-running server.
        return


class UserScriptServer(QuietHTTPServer):
    def __init__(
        self,
        server_address: tuple[str, int],
        handler_class: type[BaseHTTPRequestHandler],
        script_path: Path,
        changelog_path: Path,
    ) -> None:
        super().__init__(server_address, handler_class)
        self.script_path = script_path
        self.changelog_path = changelog_path
        self.rate_state: dict[str, float] = {}

    def prune_rate_state(self) -> None:
        now = time.monotonic()
        stale = [ip for ip, ts in self.rate_state.items() if (now - ts)
                 > PRUNE_AFTER_SECONDS]
        for ip in stale:
            self.rate_state.pop(ip, None)


class UserScriptHandler(BaseHTTPRequestHandler):
    server_version = "weex-user-js/1.0"

    def log_message(self, format: str, *args) -> None:
        return

    def _send_bytes(self, payload: bytes, content_type: str, status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def _is_rate_limited(self) -> tuple[bool, int]:
        now = time.monotonic()
        ip = self.client_address[0]
        server = cast(UserScriptServer, self.server)
        last = server.rate_state.get(ip)
        if last is None:
            server.rate_state[ip] = now
            return False, 0
        delta = now - last
        if delta < RATE_LIMIT_SECONDS:
            remaining = int(RATE_LIMIT_SECONDS - delta + 0.999)
            return True, remaining
        server.rate_state[ip] = now
        return False, 0

    def _serve_script(self, script_path: Path) -> None:
        if not script_path.exists():
            html = build_html("文件不存在")
            self._send_bytes(html, "text/html; charset=utf-8", status=404)
            return
        try:
            payload = script_path.read_bytes()
        except OSError:
            html = build_html("文件读取失败")
            self._send_bytes(html, "text/html; charset=utf-8", status=503)
            return
        self._send_bytes(
            payload, "application/javascript; charset=utf-8", status=200
        )

    def _serve_changelog(self, changelog_path: Path) -> None:
        if not changelog_path.exists():
            html = build_html("暂无更新日志")
            self._send_bytes(html, "text/html; charset=utf-8", status=200)
            return
        try:
            content = changelog_path.read_text(encoding="utf-8")
        except OSError:
            html = build_html("日志读取失败")
            self._send_bytes(html, "text/html; charset=utf-8", status=503)
            return
        payload = build_pre_html("CHANGELOG", content)
        self._send_bytes(payload, "text/html; charset=utf-8", status=200)

    def do_GET(self) -> None:
        limited, remaining = self._is_rate_limited()
        if limited:
            html = build_html(f"{remaining}秒后再请求。")
            self._send_bytes(html, "text/html; charset=utf-8", status=429)
            return

        server = cast(UserScriptServer, self.server)
        server.prune_rate_state()

        route = urlparse(self.path).path.rstrip("/")
        if route == "/changelog":
            self._serve_changelog(server.changelog_path)
            return
        self._serve_script(server.script_path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Serve latest weex.user.js")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=9040)
    parser.add_argument(
        "--script-path",
        default=str(Path(__file__).resolve().parent /
                    "latest" / "weex.user.js"),
    )
    parser.add_argument(
        "--changelog-path",
        default=str(Path(__file__).resolve().parent /
                    "latest" / "CHANGELOG.txt"),
    )
    args = parser.parse_args()

    server = UserScriptServer(
        (args.host, args.port),
        UserScriptHandler,
        Path(args.script_path),
        Path(args.changelog_path),
    )

    print(
        "serve_latest_user_js: "
        f"http://{args.host}:{args.port} "
        f"(script={server.script_path}, changelog={server.changelog_path})"
    )
    server.serve_forever()


if __name__ == "__main__":
    main()
