#!/usr/bin/env python3
"""Storage helpers for beta results."""
import sqlite3
from pathlib import Path
from typing import Iterable

from .config import ALL_CONFIGS


def ensure_results_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS beta_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts REAL NOT NULL,
            window_name TEXT NOT NULL,
            window_hours REAL NOT NULL,
            beta REAL,
            correlation REAL,
            beta_ok INTEGER,
            beta_stable INTEGER,
            data_points INTEGER,
            error TEXT,
            updated_at REAL NOT NULL,
            updated_at_iso TEXT NOT NULL
        )
        """
    )
    conn.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS uniq_beta_results_window_ts ON beta_results(window_name, ts)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_beta_results_window_ts ON beta_results(window_name, ts)"
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_beta_results_ts ON beta_results(ts)")


def insert_beta_result(conn: sqlite3.Connection, record: dict) -> None:
    conn.execute(
        """
        INSERT OR REPLACE INTO beta_results (
            ts,
            window_name,
            window_hours,
            beta,
            correlation,
            beta_ok,
            beta_stable,
            data_points,
            error,
            updated_at,
            updated_at_iso
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            record.get("ts"),
            record.get("window_name"),
            record.get("window_hours"),
            record.get("beta"),
            record.get("correlation"),
            int(record.get("beta_ok")) if record.get("beta_ok") is not None else None,
            int(record.get("beta_stable")) if record.get("beta_stable") is not None else None,
            record.get("data_points"),
            record.get("error"),
            record.get("updated_at"),
            record.get("updated_at_iso"),
        ),
    )


def read_latest_results(conn: sqlite3.Connection) -> list[dict]:
    results = []
    for cfg in ALL_CONFIGS:
        row = conn.execute(
            """
            SELECT ts, window_name, window_hours, beta, correlation, beta_ok, beta_stable,
                   data_points, error, updated_at, updated_at_iso
            FROM beta_results
            WHERE window_name = ?
            ORDER BY ts DESC
            LIMIT 1
            """,
            (cfg.name,),
        ).fetchone()
        if not row:
            results.append(
                {
                    "name": cfg.name,
                    "emoji": cfg.emoji,
                    "window_hours": cfg.window_hours,
                    "refresh_interval": cfg.refresh_interval,
                    "error": "no_data",
                }
            )
            continue
        results.append(
            {
                "name": cfg.name,
                "emoji": cfg.emoji,
                "window_hours": row[2],
                "refresh_interval": cfg.refresh_interval,
                "beta": row[3],
                "correlation": row[4],
                "beta_ok": bool(row[5]) if row[5] is not None else None,
                "beta_stable": bool(row[6]) if row[6] is not None else None,
                "data_points": row[7],
                "error": row[8],
                "updated_at": row[9],
                "updated_at_iso": row[10],
            }
        )
    return results


def prune_if_oversize(db_path: Path, max_bytes: int) -> bool:
    if not db_path.exists():
        return False
    if db_path.stat().st_size <= max_bytes:
        return False
    conn = sqlite3.connect(db_path)
    try:
        ensure_results_table(conn)
        conn.execute(
            """
            DELETE FROM beta_results
            WHERE id IN (
                SELECT id FROM beta_results
                ORDER BY ts ASC
                LIMIT 1000
            )
            """
        )
        conn.commit()
    finally:
        conn.close()
    return True
