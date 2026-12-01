"""Latest price fetcher."""
from collections.abc import Iterable
import sqlite3
import time
from pathlib import Path


CAPTURE_WINDOW_HOURS = 12.0


def fetch_latest_prices(db_path: Path) -> dict:
    if not db_path.exists():
        return {"btc": None, "eth": None}
    try:
        conn = sqlite3.connect(db_path, timeout=0.2)
        conn.execute("PRAGMA busy_timeout=200;")
        cursor = conn.cursor()
        cursor.execute(
            "SELECT timestamp, price FROM ticks WHERE symbol = 'BTCUSDT' ORDER BY timestamp DESC LIMIT 1"
        )
        btc_row = cursor.fetchone()
        cursor.execute(
            "SELECT timestamp, price FROM ticks WHERE symbol = 'ETHUSDT' ORDER BY timestamp DESC LIMIT 1"
        )
        eth_row = cursor.fetchone()
    except sqlite3.Error:
        return {"btc": None, "eth": None}
    finally:
        if 'conn' in locals():
            conn.close()
    return {
        "btc": {"ts": btc_row[0], "price": btc_row[1]} if btc_row else None,
        "eth": {"ts": eth_row[0], "price": eth_row[1]} if eth_row else None,
    }


def fetch_capture_stats(
    db_path: Path, window_hours: float = CAPTURE_WINDOW_HOURS
) -> dict:
    """Return raw DOM tick counts in the collector's rolling retention window."""
    return fetch_capture_stats_by_window(db_path, [window_hours])[float(window_hours)]


def fetch_capture_stats_by_window(
    db_path: Path,
    window_hours: Iterable[float],
    *,
    now: float | None = None,
) -> dict[float, dict]:
    """Return raw BTC/ETH tick counts for multiple rolling windows in one query."""
    windows = sorted({float(hours) for hours in window_hours}, reverse=True)
    if not windows:
        return {}

    def empty_stats(hours: float) -> dict:
        return {
            "window_hours": hours,
            "total_points": 0,
            "btc_points": 0,
            "eth_points": 0,
            "oldest_ts": None,
            "newest_ts": None,
        }

    empty = {hours: empty_stats(hours) for hours in windows}
    if any(hours <= 0 for hours in windows) or not db_path.exists():
        return empty

    current_time = time.time() if now is None else float(now)
    cutoffs = [current_time - hours * 60 * 60 for hours in windows]
    window_columns = ", ".join(
        "SUM(CASE WHEN timestamp >= ? THEN 1 ELSE 0 END), "
        "MIN(CASE WHEN timestamp >= ? THEN timestamp END), "
        "MAX(CASE WHEN timestamp >= ? THEN timestamp END)"
        for _ in windows
    )
    query_params = [cutoff for cutoff in cutoffs for _ in range(3)]
    try:
        conn = sqlite3.connect(db_path, timeout=0.2)
        conn.execute("PRAGMA busy_timeout=200;")
        rows = conn.execute(
            f"""
            SELECT symbol, {window_columns}
            FROM ticks
            WHERE symbol IN ('BTCUSDT', 'ETHUSDT') AND timestamp >= ?
            GROUP BY symbol
            """,
            (*query_params, min(cutoffs)),
        ).fetchall()
    except sqlite3.Error:
        return empty
    finally:
        if "conn" in locals():
            conn.close()

    by_symbol = {}
    for row in rows:
        symbol = row[0]
        by_symbol[symbol] = [
            (
                int(row[1 + index * 3] or 0),
                row[2 + index * 3],
                row[3 + index * 3],
            )
            for index in range(len(windows))
        ]

    empty_symbol = [(0, None, None)] * len(windows)
    btc_stats = by_symbol.get("BTCUSDT", empty_symbol)
    eth_stats = by_symbol.get("ETHUSDT", empty_symbol)

    result = {}
    for index, hours in enumerate(windows):
        btc_count, btc_oldest, btc_newest = btc_stats[index]
        eth_count, eth_oldest, eth_newest = eth_stats[index]
        timestamps = [
            value
            for value in (btc_oldest, btc_newest, eth_oldest, eth_newest)
            if value is not None
        ]
        result[hours] = {
            "window_hours": hours,
            "total_points": btc_count + eth_count,
            "btc_points": btc_count,
            "eth_points": eth_count,
            "oldest_ts": min(timestamps) if timestamps else None,
            "newest_ts": max(timestamps) if timestamps else None,
        }
    return result
