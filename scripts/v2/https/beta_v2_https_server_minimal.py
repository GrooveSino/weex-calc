#!/usr/bin/env python3
"""Minimal beta v2 HTTP server (summary only)."""

import argparse
import json
import re
import sqlite3
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

DEFAULT_DB_PATH = "data/beta_v2.db"
DEFAULT_SECRET_PATH = "keysecret"
RATE_LIMIT_PER_SEC = 30
RATE_STATE_TTL_SEC = 300
RATE_STATE_PRUNE_INTERVAL_SEC = 60
MAX_RATE_STATE = 4096


def fetch_latest_summary(conn: sqlite3.Connection) -> dict | None:
    row = conn.execute(
        """
        SELECT ts, ts_iso, beta_final, beta_final_raw, confidence, sigma_final, weight_info
        FROM beta_v2
        ORDER BY ts DESC
        LIMIT 1
        """
    ).fetchone()
    if not row:
        return None
    return {
        "ts": row[0],
        "ts_iso": row[1],
        "beta_final": row[2],
        "beta_final_raw": row[3],
        "confidence": row[4],
        "sigma_final": row[5],
    }


def build_payload(db_path: Path) -> dict:
    if not db_path.exists():
        return {"error": "db_not_found"}
    try:
        conn = sqlite3.connect(db_path, timeout=1.0)
    except sqlite3.Error:
        return {"error": "db_open_failed"}
    try:
        conn.execute("PRAGMA busy_timeout=1000;")
        summary = fetch_latest_summary(conn)
        if summary:
            epsilon_final = compute_epsilon_final(conn, summary.get("weight_info"))
            summary["epsilon_final"] = epsilon_final
            summary.pop("weight_info", None)
    except sqlite3.Error:
        return {"error": "db_read_failed"}
    finally:
        conn.close()
    if not summary:
        return {"error": "no_data"}
    return {"ts": time.time(), "summary": summary}


def parse_weight_info(weight_info: str | None) -> dict[float, float]:
    if not weight_info:
        return {}
    weights: dict[float, float] = {}
    for match in re.finditer(r"(\d+(?:\.\d+)?)h:\s*([0-9.]+)\s*\*", weight_info):
        hours = float(match.group(1))
        weight = float(match.group(2))
        weights[hours] = weight
    return weights


def fetch_latest_residual(conn: sqlite3.Connection, window_hours: float) -> float | None:
    row = conn.execute(
        """
        SELECT residual_latest
        FROM beta_v2
        WHERE window_hours = ?
        ORDER BY ts DESC
        LIMIT 1
        """,
        (window_hours,),
    ).fetchone()
    return None if not row else row[0]


def compute_epsilon_final(conn: sqlite3.Connection, weight_info: str | None) -> float | None:
    weights = parse_weight_info(weight_info)
    if not weights:
        return None
    total = 0.0
    weight_sum = 0.0
    for hours, weight in weights.items():
        residual = fetch_latest_residual(conn, hours)
        if residual is None:
            continue
        total += weight * residual
        weight_sum += weight
    return total / weight_sum if weight_sum > 0 else None


def load_secrets(path: Path) -> list[str]:
    if not path.exists():
        return []
    lines = [
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    return lines


def main() -> None:
    parser = argparse.ArgumentParser(description="Beta v2 minimal HTTP server")
    parser.add_argument("--db-path", default=DEFAULT_DB_PATH)
    parser.add_argument("--secret-path", default=DEFAULT_SECRET_PATH)
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=9030)
    args = parser.parse_args()
    db_path = Path(args.db_path)
    secret_path = Path(args.secret_path)
    secrets = load_secrets(secret_path)
    rate_state: dict[str, dict[str, float | int]] = {}
    rate_state_lock = threading.Lock()
    rate_state_last_prune = {"ts": 0.0}

    def prune_rate_state(now: float) -> None:
        should_prune = (now - rate_state_last_prune["ts"]) >= RATE_STATE_PRUNE_INTERVAL_SEC
        over_limit = len(rate_state) > MAX_RATE_STATE
        if not should_prune and not over_limit:
            return
        rate_state_last_prune["ts"] = now
        stale_ips = [
            ip
            for ip, state in rate_state.items()
            if (now - float(state.get("window_start", now))) >= RATE_STATE_TTL_SEC
        ]
        for ip in stale_ips:
            rate_state.pop(ip, None)
        if len(rate_state) <= MAX_RATE_STATE:
            return
        excess = len(rate_state) - MAX_RATE_STATE
        oldest = sorted(
            rate_state.items(), key=lambda item: float(item[1].get("window_start", now))
        )[:excess]
        for ip, _ in oldest:
            rate_state.pop(ip, None)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args) -> None:
            return

        def _send_json(self, payload: dict, status: int = 200) -> None:
            data = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(data)

        def _is_authorized(self) -> bool:
            if not secrets:
                return False
            auth = self.headers.get("X-Auth", "").strip()
            return bool(auth) and auth in secrets

        def _is_rate_limited(self) -> bool:
            now = time.time()
            ip = self.client_address[0]
            with rate_state_lock:
                prune_rate_state(now)
                state = rate_state.get(ip)
                if not state:
                    rate_state[ip] = {"window_start": now, "count": 1}
                    return False
                window_start = float(state["window_start"])
                count = int(state["count"])
                if now - window_start >= 1.0:
                    state["window_start"] = now
                    state["count"] = 1
                    return False
                if count >= RATE_LIMIT_PER_SEC:
                    return True
                state["count"] = count + 1
                return False

        def do_OPTIONS(self) -> None:
            if self._is_rate_limited():
                self._send_json({"error": "rate_limited"}, status=429)
                return
            self.send_response(204)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Auth")
            self.end_headers()

        def do_GET(self) -> None:
            if self.path in ("/", "/api/minimal"):
                if self._is_rate_limited():
                    self._send_json({"error": "rate_limited"}, status=429)
                    return
                if not self._is_authorized():
                    self._send_json({"error": "unauthorized"}, status=401)
                    return
                payload = build_payload(db_path)
                status = 200 if "error" not in payload else 503
                self._send_json(payload, status=status)
                return
            self.send_error(404, "not found")

    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(
        f"beta v2 http minimal: http://{args.host}:{args.port} (db={db_path}, secret={secret_path})"
    )
    server.serve_forever()


if __name__ == "__main__":
    main()
