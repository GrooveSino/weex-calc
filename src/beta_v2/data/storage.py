"""SQLite storage for beta v2 results."""
import sqlite3
import time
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
            residual_mean REAL,
            residual_latest REAL,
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
            sigma_final REAL,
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
    try:
        conn.execute("ALTER TABLE beta_v2 ADD COLUMN sigma_final REAL")
    except sqlite3.Error:
        pass
    try:
        conn.execute("ALTER TABLE beta_v2 ADD COLUMN residual_mean REAL")
    except sqlite3.Error:
        pass
    try:
        conn.execute("ALTER TABLE beta_v2 ADD COLUMN residual_latest REAL")
    except sqlite3.Error:
        pass
    conn.execute("CREATE INDEX IF NOT EXISTS idx_beta_v2_ts ON beta_v2(ts)")
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_beta_v2_window_ts ON beta_v2(window_name, ts)")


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
            residual_mean,
            residual_latest,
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
            sigma_final,
            weight_mode,
            ema_alpha,
            weight_info,
            btc_price,
            btc_ts,
            eth_price,
            eth_ts
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
            record.get("residual_mean"),
            record.get("residual_latest"),
            record.get("cov"),
            record.get("var_eth"),
            record.get("std_btc"),
            record.get("std_eth"),
            record.get("beta_std"),
            int(record["beta_stable"]) if record.get("beta_stable") is not None else None,
            record.get("data_points"),
            record.get("error"),
            record.get("updated_at"),
            record.get("updated_at_iso"),
            record.get("beta_final"),
            record.get("beta_final_raw"),
            record.get("confidence"),
            record.get("sigma_final"),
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
    last_exc: Exception | None = None
    for attempt in range(5):
        conn = sqlite3.connect(db_path, timeout=2.0)
        try:
            conn.execute("PRAGMA busy_timeout=2000;")
            conn.execute("PRAGMA journal_mode=WAL;")
            ensure_beta_v2_table(conn)
            for record in records:
                insert_beta_v2(conn, record)
            conn.commit()
            return
        except sqlite3.OperationalError as exc:
            last_exc = exc
            if "locked" in str(exc).lower() or "busy" in str(exc).lower():
                time.sleep(0.2 * (attempt + 1))
                continue
            raise
        finally:
            conn.close()
    if last_exc:
        raise last_exc


def cleanup_beta_v2(db_path: Path, cutoff_ts: float) -> int:
    """Delete persisted beta results older than ``cutoff_ts``."""
    conn = sqlite3.connect(db_path, timeout=2.0)
    try:
        conn.execute("PRAGMA busy_timeout=2000;")
        cursor = conn.execute("DELETE FROM beta_v2 WHERE ts < ?", (cutoff_ts,))
        conn.commit()
        conn.execute("PRAGMA wal_checkpoint(PASSIVE);")
        return cursor.rowcount
    finally:
        conn.close()


def read_total_rows(db_path: Path) -> int | None:
    try:
        conn = sqlite3.connect(db_path, timeout=2.0)
    except sqlite3.Error:
        return None
    try:
        conn.execute("PRAGMA busy_timeout=2000;")
        row = conn.execute("SELECT COUNT(*) FROM beta_v2").fetchone()
        return int(row[0]) if row else None
    except sqlite3.Error:
        return None
    finally:
        conn.close()


def read_latest_summary(conn: sqlite3.Connection) -> dict | None:
    row = conn.execute(
        """
        SELECT ts, ts_iso, beta_final, beta_final_raw, confidence,
               sigma_final, weight_mode, ema_alpha, weight_info,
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
        "sigma_final": row[5],
        "weight_mode": row[6],
        "ema_alpha": row[7],
        "weight_info": row[8],
        "latest_prices": {
            "btc": {"price": row[9], "ts": row[10]} if row[9] is not None else None,
            "eth": {"price": row[11], "ts": row[12]} if row[11] is not None else None,
        },
    }


def read_latest_minimal(conn: sqlite3.Connection) -> dict | None:
    row = conn.execute(
        """
        SELECT ts, ts_iso, beta_final, beta_final_raw, confidence, sigma_final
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


def read_latest_windows(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute(
        """
        SELECT window_name, window_hours, beta, correlation, alpha, residual_std,
               residual_mean, residual_latest, cov, var_eth, std_btc, std_eth,
               beta_std, beta_stable, data_points, error, updated_at, updated_at_iso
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
                "residual_mean": row[6],
                "residual_latest": row[7],
                "cov": row[8],
                "var_eth": row[9],
                "std_btc": row[10],
                "std_eth": row[11],
                "beta_std": row[12],
                "beta_stable": bool(row[13]) if row[13] is not None else None,
                "data_points": row[14],
                "error": row[15],
                "updated_at": row[16],
                "updated_at_iso": row[17],
            }
        )
    return results
