"""HTTP server for SQLite-backed diff viewer."""
import http.server
import json
import sqlite3
import urllib.parse
from pathlib import Path


def find_latest_db(output_prefix: str) -> Path | None:
    root = Path("outputs") / "diff" / output_prefix
    if not root.exists():
        return None
    candidates = list(root.glob(f"*/{output_prefix}.sqlite"))
    if not candidates:
        return None
    return max(candidates, key=lambda p: p.stat().st_mtime)


def query_range(conn: sqlite3.Connection) -> dict:
    row = conn.execute("SELECT MIN(ts), MAX(ts) FROM diff_records").fetchone()
    symbols = [r[0] for r in conn.execute("SELECT DISTINCT symbol FROM diff_records ORDER BY symbol")]
    sources = [r[0] for r in conn.execute("SELECT DISTINCT source FROM diff_records ORDER BY source")]
    return {
        "min_ts": row[0],
        "max_ts": row[1],
        "symbols": symbols,
        "sources": sources,
    }


def query_records(
    conn: sqlite3.Connection,
    symbol: str,
    source: str,
    start_ts: float,
    end_ts: float,
    limit: int,
) -> list[list[float]]:
    cursor = conn.execute(
        """
        SELECT ts, weex_price, binance_mid, diff_abs, diff_pct, time_delta
        FROM diff_records
        WHERE symbol = ? AND source = ? AND ts BETWEEN ? AND ?
        ORDER BY ts
        LIMIT ?
        """,
        (symbol, source, start_ts, end_ts, limit),
    )
    return [list(row) for row in cursor.fetchall()]


def query_latest(conn: sqlite3.Connection, symbol: str) -> dict | None:
    row = conn.execute(
        """
        SELECT symbol, ts, weex_price, binance_mid, diff_abs, diff_pct, time_delta, source
        FROM diff_records
        WHERE symbol = ?
        ORDER BY ts DESC
        LIMIT 1
        """,
        (symbol,),
    ).fetchone()
    if not row:
        return None
    return {
        "symbol": row[0],
        "ts": row[1],
        "weex_price": row[2],
        "binance_mid": row[3],
        "diff_abs": row[4],
        "diff_pct": row[5],
        "time_delta": row[6],
        "source": row[7],
    }


class DiffWebHandler(http.server.BaseHTTPRequestHandler):
    def __init__(self, *args, db_path: Path, web_path: Path, **kwargs) -> None:
        self._db_path = db_path
        self._web_path = web_path
        super().__init__(*args, **kwargs)

    def log_message(self, format: str, *args) -> None:
        return

    def _send_json(self, payload: dict, status: int = 200) -> None:
        data = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _send_file(self, path: Path) -> None:
        if not path.exists():
            self.send_error(404, "file not found")
            return
        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path in ("/", "/index.html"):
            self._send_file(self._web_path)
            return
        if parsed.path == "/api/meta":
            with sqlite3.connect(self._db_path) as conn:
                payload = query_range(conn)
            self._send_json(payload)
            return
        if parsed.path == "/api/records":
            params = urllib.parse.parse_qs(parsed.query)
            symbol = params.get("symbol", [None])[0]
            source = params.get("source", [None])[0]
            if not symbol or not source:
                self._send_json({"error": "missing symbol/source"}, status=400)
                return
            start_raw = params.get("start", [None])[0]
            end_raw = params.get("end", [None])[0]
            limit = int(params.get("limit", ["5000"])[0])
            with sqlite3.connect(self._db_path) as conn:
                min_ts, max_ts = conn.execute("SELECT MIN(ts), MAX(ts) FROM diff_records").fetchone()
                if min_ts is None or max_ts is None:
                    self._send_json({"data": [], "min_ts": None, "max_ts": None})
                    return
                start_ts = float(start_raw) if start_raw else max(min_ts, max_ts - 3600)
                end_ts = float(end_raw) if end_raw else max_ts
                data = query_records(conn, symbol, source, start_ts, end_ts, limit)
            self._send_json(
                {
                    "data": data,
                    "min_ts": min_ts,
                    "max_ts": max_ts,
                    "start": start_ts,
                    "end": end_ts,
                }
            )
            return
        if parsed.path == "/api/latest":
            params = urllib.parse.parse_qs(parsed.query)
            symbol = params.get("symbol", [None])[0]
            if not symbol:
                self._send_json({"error": "missing symbol"}, status=400)
                return
            with sqlite3.connect(self._db_path) as conn:
                latest = query_latest(conn, symbol)
            self._send_json({"latest": latest})
            return
        self.send_error(404, "not found")


class WebServer:
    def __init__(self, db_path: Path, web_path: Path, host: str, port: int) -> None:
        self.db_path = db_path
        self.web_path = web_path
        self.host = host
        self.port = port
        self._server: http.server.ThreadingHTTPServer | None = None

    def serve(self) -> None:
        def handler(*args, **kwargs):
            DiffWebHandler(*args, db_path=self.db_path, web_path=self.web_path, **kwargs)

        server = http.server.ThreadingHTTPServer((self.host, self.port), handler)
        self._server = server
        try:
            server.serve_forever()
        finally:
            server.server_close()
