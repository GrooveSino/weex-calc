#!/usr/bin/env python3
"""Diagnose ticks freshness and variance issues for beta_v2."""

import time
from pathlib import Path
import sys

import numpy as np
import sqlite3
import typer

ROOT = Path(__file__).resolve()
while ROOT != ROOT.parent and not (ROOT / "src").exists():
    ROOT = ROOT.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.beta_v1.calculator import BetaCalculator

app = typer.Typer(add_completion=False)


def fetch_range_stats(conn: sqlite3.Connection, symbol: str, window_sec: int) -> dict:
    row = conn.execute(
        """
        SELECT
            COUNT(*) AS cnt,
            COUNT(DISTINCT price) AS distinct_price,
            MIN(price) AS min_price,
            MAX(price) AS max_price,
            MIN(timestamp) AS min_ts,
            MAX(timestamp) AS max_ts
        FROM ticks
        WHERE symbol = ? AND timestamp >= strftime('%s','now') - ?
        """,
        (symbol, window_sec),
    ).fetchone()
    if not row:
        return {}
    return {
        "cnt": row[0],
        "distinct_price": row[1],
        "min_price": row[2],
        "max_price": row[3],
        "min_ts": row[4],
        "max_ts": row[5],
    }


def fetch_max_gap(conn: sqlite3.Connection, symbol: str, window_sec: int) -> float | None:
    row = conn.execute(
        """
        WITH t AS (
          SELECT timestamp, LAG(timestamp) OVER (ORDER BY timestamp) AS prev
          FROM ticks
          WHERE symbol = ? AND timestamp >= strftime('%s','now') - ?
        )
        SELECT MAX(timestamp - prev) AS max_gap FROM t
        """,
        (symbol, window_sec),
    ).fetchone()
    return None if not row else row[0]


def print_stats(label: str, stats: dict, max_gap: float | None) -> None:
    print(f"[{label}] cnt={stats.get('cnt')} distinct={stats.get('distinct_price')} "
          f"min={stats.get('min_price')} max={stats.get('max_price')} "
          f"min_ts={stats.get('min_ts')} max_ts={stats.get('max_ts')} max_gap={max_gap}")


@app.command()
def main(
    db_path: Path = typer.Option("data/weex.db", "--db-path", "-d"),
    window_hours: float = typer.Option(2.0, "--window-hours", "-w"),
    resample_interval: int = typer.Option(5, "--resample-interval", "-i"),
) -> None:
    now = time.time()
    print(f"db={db_path} now={now}")

    conn = sqlite3.connect(db_path)
    try:
        conn.execute("PRAGMA busy_timeout=200;")
        for symbol in ("BTCUSDT", "ETHUSDT"):
            stats = fetch_range_stats(conn, symbol, int(window_hours * 3600))
            max_gap = fetch_max_gap(conn, symbol, int(window_hours * 3600))
            print_stats(symbol, stats, max_gap)
    finally:
        conn.close()

    calc = BetaCalculator(db_path)
    btc, eth = calc.get_data(window_hours, now)
    if btc is None or eth is None:
        print("aligned=none reason=no_data")
        return
    btc_p, eth_p = calc.align_data(btc, eth, interval=resample_interval)
    if btc_p is None or eth_p is None:
        print("aligned=none reason=align_failed")
        return
    r_btc = calc.calculate_log_returns(btc_p)
    r_eth = calc.calculate_log_returns(eth_p)
    var_eth = np.var(r_eth) if r_eth is not None else None
    cov = np.cov(r_btc, r_eth)[0, 1] if r_btc is not None and r_eth is not None else None
    print(
        f"aligned_points={len(eth_p)} returns={len(r_eth) if r_eth is not None else 0} "
        f"var_eth={var_eth} cov={cov} unique_eth={len(set(eth_p))} unique_btc={len(set(btc_p))}"
    )


if __name__ == "__main__":
    app()
