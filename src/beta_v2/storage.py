"""SQLite storage for beta v2 results."""
import sqlite3
from pathlib import Path


def ensure_beta_v2_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS beta_v2 (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts REAL NOT NULL,
            ts_iso TEXT NOT NULL,
            window_name TEXT NOT NULL,
            window_hours REAL NOT NULL,
            beta REAL,
            correlation REAL,
            alpha REAL,
            residual_std REAL,
            cov REAL,
            var_eth REAL,
            std_btc REAL,
            std_eth REAL,
            beta_std REAL,
            beta_stable INTEGER,
            data_points INTEGER,
            error TEXT,
            updated_at REAL NOT NULL,
            updated_at_iso TEXT NOT NULL,
            beta_final REAL,
            beta_final_raw REAL,
            confidence REAL,
            weight_mode TEXT,
            ema_alpha REAL,
            weight_info TEXT,
            btc_price REAL,
            btc_ts REAL,
            eth_price REAL,
            eth_ts REAL
        )
        """
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_beta_v2_ts ON beta_v2(ts)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_beta_v2_window_ts ON beta_v2(window_name, ts)")


def insert_beta_v2(conn: sqlite3.Connection, record: dict) -> None:
    conn.execute(
        """
        INSERT INTO beta_v2 (
            ts,
            ts_iso,
            window_name,
            window_hours,
            beta,
            correlation,
            alpha,
            residual_std,
            cov,
            var_eth,
            std_btc,
            std_eth,
            beta_std,
            beta_stable,
            data_points,
            error,
            updated_at,
            updated_at_iso,
            beta_final,
            beta_final_raw,
            confidence,
            weight_mode,
            ema_alpha,
            weight_info,
            btc_price,
            btc_ts,
            eth_price,
            eth_ts
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            record.get("ts"),
            record.get("ts_iso"),
            record.get("window_name"),
            record.get("window_hours"),
            record.get("beta"),
            record.get("correlation"),
            record.get("alpha"),
            record.get("residual_std"),
            record.get("cov"),
            record.get("var_eth"),
            record.get("std_btc"),
            record.get("std_eth"),
            record.get("beta_std"),
            int(record.get("beta_stable")) if record.get("beta_stable") is not None else None,
            record.get("data_points"),
            record.get("error"),
            record.get("updated_at"),
            record.get("updated_at_iso"),
            record.get("beta_final"),
            record.get("beta_final_raw"),
            record.get("confidence"),
            record.get("weight_mode"),
            record.get("ema_alpha"),
            record.get("weight_info"),
            record.get("btc_price"),
            record.get("btc_ts"),
            record.get("eth_price"),
            record.get("eth_ts"),
        ),
    )


def write_beta_v2(db_path: Path, records: list[dict]) -> None:
    conn = sqlite3.connect(db_path)
    try:
        ensure_beta_v2_table(conn)
        for record in records:
            insert_beta_v2(conn, record)
        conn.commit()
    finally:
        conn.close()


def read_latest_summary(conn: sqlite3.Connection) -> dict | None:
    row = conn.execute(
        """
        SELECT ts, ts_iso, beta_final, beta_final_raw, confidence,
               weight_mode, ema_alpha, weight_info,
               btc_price, btc_ts, eth_price, eth_ts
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
        "weight_mode": row[5],
        "ema_alpha": row[6],
        "weight_info": row[7],
        "latest_prices": {
            "btc": {"price": row[8], "ts": row[9]} if row[8] is not None else None,
            "eth": {"price": row[10], "ts": row[11]} if row[10] is not None else None,
        },
    }


def read_latest_windows(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute(
        """
        SELECT window_name, window_hours, beta, correlation, alpha, residual_std,
               cov, var_eth, std_btc, std_eth, beta_std, beta_stable,
               data_points, error, updated_at, updated_at_iso
        FROM beta_v2
        WHERE ts IN (SELECT MAX(ts) FROM beta_v2 GROUP BY window_name)
        ORDER BY window_hours DESC
        """
    ).fetchall()
    results = []
    for row in rows:
        results.append(
            {
                "name": row[0],
                "window_hours": row[1],
                "beta": row[2],
                "correlation": row[3],
                "alpha": row[4],
                "residual_std": row[5],
                "cov": row[6],
                "var_eth": row[7],
                "std_btc": row[8],
                "std_eth": row[9],
                "beta_std": row[10],
                "beta_stable": bool(row[11]) if row[11] is not None else None,
                "data_points": row[12],
                "error": row[13],
                "updated_at": row[14],
                "updated_at_iso": row[15],
            }
        )
    return results
