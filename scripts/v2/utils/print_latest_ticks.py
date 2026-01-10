#!/usr/bin/env python3
"""Print latest BTC/ETH ticks from SQLite continuously."""

import time
from pathlib import Path

import sqlite3
import typer


app = typer.Typer(add_completion=False)


def fetch_latest(conn: sqlite3.Connection) -> dict:
    cursor = conn.execute(
        """
        SELECT symbol, timestamp, price
        FROM ticks
        WHERE symbol IN ('BTCUSDT', 'ETHUSDT')
        ORDER BY timestamp DESC
        """
    )
    rows = cursor.fetchall()
    latest = {}
    for symbol, ts, price in rows:
        if symbol not in latest:
            latest[symbol] = (ts, price)
        if len(latest) == 2:
            break
    return latest


@app.command()
def main(
    db_path: Path = typer.Option(
        "data/weex.db", "--db-path", "-d", help="SQLite DB path"
    ),
    interval: float = typer.Option(
        1.0, "--interval", "-i", help="Refresh interval (seconds)"
    ),
) -> None:
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("PRAGMA busy_timeout=200;")
        while True:
            latest = fetch_latest(conn)
            btc = latest.get("BTCUSDT")
            eth = latest.get("ETHUSDT")
            btc_text = f"{btc[1]:.2f} @ {btc[0]:.3f}" if btc else "--"
            eth_text = f"{eth[1]:.2f} @ {eth[0]:.3f}" if eth else "--"
            print(f"BTC {btc_text} | ETH {eth_text}")
            time.sleep(interval)
    except KeyboardInterrupt:
        return
    finally:
        conn.close()


if __name__ == "__main__":
    app()
