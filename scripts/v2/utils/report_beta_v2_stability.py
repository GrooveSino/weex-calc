#!/usr/bin/env python3
"""Report beta_v2 stability values to help choose a threshold."""

import argparse
import sqlite3
from pathlib import Path
from typing import Iterable
import sys


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    values = sorted(values)
    if len(values) == 1:
        return values[0]
    k = (len(values) - 1) * p
    f = int(k)
    c = min(f + 1, len(values) - 1)
    if f == c:
        return values[f]
    d0 = values[f] * (c - k)
    d1 = values[c] * (k - f)
    return d0 + d1


def summarize(name: str, values: list[float]) -> None:
    if not values:
        print(f"{name}: no data")
        return
    print(f"{name}: count={len(values)}")
    print(
        f"  min={min(values):.6f}  median={percentile(values, 0.5):.6f}  p75={percentile(values, 0.75):.6f}"
    )
    print(
        f"  p90={percentile(values, 0.9):.6f}  p95={percentile(values, 0.95):.6f}  max={max(values):.6f}"
    )


def fetch_rows(conn: sqlite3.Connection) -> Iterable[tuple]:
    return conn.execute(
        """
        SELECT window_name, beta, beta_std, updated_at
        FROM beta_v2
        WHERE beta IS NOT NULL AND beta_std IS NOT NULL
        """
    ).fetchall()


def main() -> None:
    parser = argparse.ArgumentParser(description="Beta v2 stability report")
    parser.add_argument("--db-path", default="data/beta_v2.db")
    args = parser.parse_args()

    root = Path(__file__).resolve()
    while root != root.parent and not (root / "src").exists():
        root = root.parent
    src_root = root / "src"
    if str(src_root) not in sys.path:
        sys.path.insert(0, str(src_root))
    db_path = Path(args.db_path)
    if not db_path.exists():
        print(f"db not found: {db_path}")
        return

    conn = sqlite3.connect(db_path)
    try:
        rows = fetch_rows(conn)
    finally:
        conn.close()

    per_window_std: dict[str, list[float]] = {}
    per_window_ratio: dict[str, list[float]] = {}
    timestamps: list[float] = []

    for name, beta, beta_std, updated_at in rows:
        if updated_at is not None:
            timestamps.append(float(updated_at))
        per_window_std.setdefault(name, []).append(float(beta_std))
        ratio = float(beta_std) / abs(float(beta)) if beta not in (0, None) else 0.0
        per_window_ratio.setdefault(name, []).append(ratio)

    print("Stability report (beta_std):")
    for name, values in per_window_std.items():
        summarize(name, values)

    print("\nStability report (beta_std / |beta|):")
    for name, values in per_window_ratio.items():
        summarize(name, values)

    if timestamps:
        print(f"\nTime range: {min(timestamps):.0f} -> {max(timestamps):.0f} (unix)")


if __name__ == "__main__":
    main()
