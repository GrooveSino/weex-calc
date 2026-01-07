"""Latest price fetcher."""
from pathlib import Path
import sqlite3


def fetch_latest_prices(db_path: Path) -> dict:
    if not db_path.exists():
        return {"btc": None, "eth": None}
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT timestamp, price FROM ticks WHERE symbol = 'BTCUSDT' ORDER BY timestamp DESC LIMIT 1"
    )
    btc_row = cursor.fetchone()
    cursor.execute(
        "SELECT timestamp, price FROM ticks WHERE symbol = 'ETHUSDT' ORDER BY timestamp DESC LIMIT 1"
    )
    eth_row = cursor.fetchone()
    conn.close()
    return {
        "btc": {"ts": btc_row[0], "price": btc_row[1]} if btc_row else None,
        "eth": {"ts": eth_row[0], "price": eth_row[1]} if eth_row else None,
    }
