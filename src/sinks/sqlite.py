"""SQLite sink for price diff records."""
import sqlite3
import time
from contextlib import suppress
from pathlib import Path

from src.core.types import PriceDiff


class SQLiteSink:
    def __init__(self, db_path: Path, batch_size: int = 200, flush_interval: float = 1.0, threshold_pct: float = 0.0) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.batch_size = batch_size
        self.flush_interval = flush_interval
        self.threshold_pct = threshold_pct
        self._conn = sqlite3.connect(self.db_path)
        self._conn.execute("PRAGMA journal_mode=WAL;")
        self._conn.execute("PRAGMA synchronous=NORMAL;")
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS diff_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                ts REAL NOT NULL,
                weex_price REAL NOT NULL,
                binance_mid REAL NOT NULL,
                diff_abs REAL NOT NULL,
                diff_pct REAL NOT NULL,
                time_delta REAL NOT NULL,
                source TEXT NOT NULL,
                is_large INTEGER NOT NULL
            )
            """
        )
        self._conn.execute("CREATE INDEX IF NOT EXISTS idx_diff_symbol_ts ON diff_records(symbol, ts);")
        self._conn.execute("CREATE INDEX IF NOT EXISTS idx_diff_source ON diff_records(source);")
        self._pending: list[tuple] = []
        self._last_flush = time.monotonic()

    def write(self, diff: PriceDiff, origin: str | None = None) -> None:
        source = "unknown"
        if origin == "weex":
            source = "compare"
        elif origin == "binance":
            source = "all"
        is_large = int(abs(diff.diff_pct) >= self.threshold_pct)
        self._pending.append(
            (
                diff.symbol,
                diff.ts,
                diff.price_a,
                diff.price_b,
                diff.diff_abs,
                diff.diff_pct,
                diff.time_delta,
                source,
                is_large,
            )
        )
        if len(self._pending) >= self.batch_size or (time.monotonic() - self._last_flush) >= self.flush_interval:
            self.flush()

    def flush(self) -> None:
        if not self._pending:
            return
        self._conn.executemany(
            """
            INSERT INTO diff_records (
                symbol,
                ts,
                weex_price,
                binance_mid,
                diff_abs,
                diff_pct,
                time_delta,
                source,
                is_large
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            self._pending,
        )
        self._conn.commit()
        self._pending.clear()
        self._last_flush = time.monotonic()

    def close(self) -> None:
        with suppress(Exception):
            self.flush()
        with suppress(Exception):
            self._conn.close()
