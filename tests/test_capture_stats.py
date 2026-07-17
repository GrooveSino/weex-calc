import sqlite3
import tempfile
import unittest
from pathlib import Path

from beta_v2.data.prices import fetch_capture_stats_by_window


class CaptureStatsTest(unittest.TestCase):
    def test_counts_ticks_within_each_window(self) -> None:
        now = 100_000.0
        with tempfile.TemporaryDirectory() as directory:
            db_path = Path(directory) / "ticks.db"
            conn = sqlite3.connect(db_path)
            conn.execute(
                "CREATE TABLE ticks (symbol TEXT, timestamp REAL, price REAL)"
            )
            for symbol in ("BTCUSDT", "ETHUSDT"):
                conn.executemany(
                    "INSERT INTO ticks VALUES (?, ?, ?)",
                    [
                        (symbol, now - age, 1.0)
                        for age in (100, 2_000, 5_000, 10_000, 50_000)
                    ],
                )
            conn.commit()
            conn.close()

            stats = fetch_capture_stats_by_window(
                db_path, [12, 2, 1, 0.5], now=now
            )

        self.assertEqual(stats[12.0]["total_points"], 8)
        self.assertEqual(stats[2.0]["total_points"], 6)
        self.assertEqual(stats[1.0]["total_points"], 4)
        self.assertEqual(stats[0.5]["total_points"], 2)
        self.assertEqual(stats[2.0]["btc_points"], 3)
        self.assertEqual(stats[2.0]["eth_points"], 3)
        self.assertEqual(stats[2.0]["oldest_ts"], now - 5_000)


if __name__ == "__main__":
    unittest.main()
