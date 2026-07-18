"""HTTP server for beta v2 dashboard."""

import json
import math
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import threading
from typing import Callable
from urllib.parse import urlsplit


HEDGE_RATIO_SCHEMA_VERSION = "1.0"
HEDGE_RATIO_MAX_AGE_SEC = 10.0


def _finite_float(value: object) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def build_hedge_ratio_payload(
    state_payload: dict | None,
    *,
    generated_at: float | None = None,
    max_age_sec: float = HEDGE_RATIO_MAX_AGE_SEC,
) -> tuple[dict, int]:
    """Build the stable read-only contract consumed by trading services."""
    now = time.time() if generated_at is None else float(generated_at)
    max_age_sec = max(0.0, float(max_age_sec))
    source = state_payload if isinstance(state_payload, dict) else {}
    beta = _finite_float(source.get("beta_final"))
    as_of = _finite_float(source.get("ts"))
    confidence = _finite_float(source.get("confidence"))
    confidence_threshold = _finite_float(source.get("confidence_threshold"))

    reasons: list[str] = []
    if beta is None or beta <= 0:
        reasons.append("beta_unavailable")
    if as_of is None:
        reasons.append("timestamp_unavailable")
    if confidence is None or confidence_threshold is None:
        reasons.append("confidence_unavailable")

    age_sec = max(0.0, now - as_of) if as_of is not None else None
    if age_sec is not None and age_sec > max_age_sec:
        reasons.append("stale")
    if (
        confidence is not None
        and confidence_threshold is not None
        and confidence < confidence_threshold
    ):
        reasons.append("low_confidence")

    unavailable = any(
        reason in reasons
        for reason in (
            "beta_unavailable",
            "timestamp_unavailable",
            "confidence_unavailable",
        )
    )
    usable = not reasons
    if unavailable:
        status = "unavailable"
        http_status = 503
    elif "stale" in reasons:
        status = "stale"
        http_status = 200
    elif "low_confidence" in reasons:
        status = "low_confidence"
        http_status = 200
    else:
        status = "ok"
        http_status = 200

    btc_weight = None
    eth_weight = None
    if beta is not None and beta > 0:
        denominator = 1.0 + beta
        btc_weight = 1.0 / denominator
        eth_weight = beta / denominator

    payload = {
        "schema_version": HEDGE_RATIO_SCHEMA_VERSION,
        "status": status,
        "usable": usable,
        "reason_codes": reasons,
        "strategy": "btc_long_eth_short",
        "as_of": as_of,
        "generated_at": now,
        "age_ms": round(age_sec * 1000) if age_sec is not None else None,
        "max_age_ms": round(max_age_sec * 1000),
        "ratio": {
            "btc_long": 1.0 if beta is not None and beta > 0 else None,
            "eth_short": beta if beta is not None and beta > 0 else None,
            "beta": beta if beta is not None and beta > 0 else None,
        },
        "allocation": {
            "btc_long_weight": btc_weight,
            "eth_short_weight": eth_weight,
        },
        "confidence": confidence,
        "confidence_threshold": confidence_threshold,
        "source": "beta_v2",
    }
    return payload, http_status


def create_request_handler(
    html_path: Path,
    state: dict,
    lock: threading.Lock,
    debug: bool,
    *,
    time_fn: Callable[[], float] = time.time,
) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args) -> None:
            return

        def _send_json(
            self,
            payload: dict,
            status: int = 200,
            *,
            cache_control: str | None = None,
        ) -> None:
            data = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            if cache_control is not None:
                self.send_header("Cache-Control", cache_control)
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

        def _send_static(self, base_dir: Path, rel_path: str) -> None:
            safe_path = (base_dir / rel_path.lstrip("/")).resolve()
            if (
                base_dir.resolve() not in safe_path.parents
                and safe_path != base_dir.resolve()
            ):
                self.send_error(404, "not found")
                return
            if safe_path.suffix == ".css":
                content_type = "text/css; charset=utf-8"
            elif safe_path.suffix == ".js":
                content_type = "application/javascript; charset=utf-8"
            else:
                self.send_error(404, "not found")
                return
            self._send_file(safe_path, content_type)

        def do_GET(self) -> None:
            request_path = urlsplit(self.path).path
            if request_path in ("/", "/index.html"):
                self._send_file(html_path, "text/html; charset=utf-8")
                return
            if request_path.startswith("/css/"):
                css_dir = html_path.with_name("css")
                self._send_static(css_dir, request_path[len("/css/") :])
                return
            if request_path.startswith("/js/"):
                js_dir = html_path.with_name("js")
                self._send_static(js_dir, request_path[len("/js/") :])
                return
            if request_path == "/api/v1/hedge-ratio":
                with lock:
                    state_payload = state.get("payload")
                payload, status = build_hedge_ratio_payload(
                    state_payload,
                    generated_at=time_fn(),
                )
                self._send_json(
                    payload,
                    status,
                    cache_control="no-store",
                )
                return
            if request_path == "/api/state":
                with lock:
                    payload = state.get("payload")
                    last_log = state.get("last_api_log", 0.0)
                    now = time_fn()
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

    return Handler


def start_web_server(
    host: str,
    port: int,
    html_path: Path,
    state: dict,
    lock: threading.Lock,
    debug: bool,
) -> None:
    handler = create_request_handler(html_path, state, lock, debug)
    server = ThreadingHTTPServer((host, port), handler)
    server.serve_forever()
