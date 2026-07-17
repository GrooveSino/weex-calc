#!/usr/bin/env python3
"""Beta v2 monitor (OLS + frequency blending)."""

import argparse
import json
from datetime import datetime
from pathlib import Path
import threading
import time
import sys
import sqlite3

from rich.live import Live

from .config import DEFAULT_CONFIG, DEFAULT_BETA_V2_DB_PATH
from .core.blending import BetaBlender
from .core.calculator import WindowCalculator
from .core.models import WindowResult
from .core.monitor import BetaMonitor
from .core.smoothing import ExponentialMA
from .data.payload import build_payload
from .data.prices import (
    CAPTURE_WINDOW_HOURS,
    fetch_capture_stats_by_window,
    fetch_latest_prices,
)
from .data.storage import (
    write_beta_v2,
    cleanup_beta_v2,
    read_latest_summary,
    read_latest_windows,
    read_total_rows,
)
from .services.webserver import start_web_server
from .ui.tui import build_layout, console
from beta_v1.calculator import BetaCalculator
from beta_v1.config import ALL_CONFIGS, DEFAULT_DB_PATH, TIMEZONE_CST

DEFAULT_MEM_LOG_PATH = Path("scripts/v2/beta_v2_mem.log")
DEFAULT_MEM_LOG_INTERVAL_SEC = 60.0


def build_cached_payload(beta_db_path: Path, ticks_db_path: Path) -> dict | None:
    try:
        conn = sqlite3.connect(beta_db_path)
    except sqlite3.Error:
        return None
    try:
        summary = read_latest_summary(conn)
        windows = read_latest_windows(conn)
    except sqlite3.Error:
        return None
    finally:
        conn.close()
    if not summary and not windows:
        return None

    ts_value = summary["ts"] if summary else time.time()
    weight_mode = summary.get("weight_mode") if summary else DEFAULT_CONFIG.weight_mode
    weight_info = summary.get("weight_info") if summary else None
    latest_prices = summary.get("latest_prices") if summary else None
    beta_final = summary.get("beta_final") if summary else None
    beta_final_raw = summary.get("beta_final_raw") if summary else None
    confidence = summary.get("confidence") if summary else None
    sigma_final = summary.get("sigma_final") if summary else None

    window_map = {item["name"]: item for item in windows}
    capture_windows = [CAPTURE_WINDOW_HOURS, *(cfg.window_hours for cfg in ALL_CONFIGS)]
    capture_stats_by_window = fetch_capture_stats_by_window(
        ticks_db_path, capture_windows
    )
    configs = []
    for cfg in ALL_CONFIGS:
        record = window_map.get(cfg.name, {})
        window_capture = capture_stats_by_window.get(float(cfg.window_hours), {})
        beta_val = record.get("beta")
        beta_std = record.get("beta_std")
        beta_volatility = (
            (beta_std / abs(beta_val))
            if beta_std is not None and beta_val not in (None, 0)
            else None
        )
        configs.append(
            {
                "name": cfg.name,
                "emoji": cfg.emoji,
                "window_hours": cfg.window_hours,
                "refresh_interval": cfg.refresh_interval,
                "beta": beta_val,
                "correlation": record.get("correlation"),
                "cov": record.get("cov"),
                "var_eth": record.get("var_eth"),
                "std_btc": record.get("std_btc"),
                "std_eth": record.get("std_eth"),
                "alpha": record.get("alpha"),
                "eps_std": record.get("residual_std"),
                "eps_mean": record.get("residual_mean"),
                "eps_latest": record.get("residual_latest"),
                "beta_volatility": beta_volatility,
                "beta_stable": record.get("beta_stable"),
                "updated_at": record.get("updated_at"),
                "capture_points": window_capture.get("total_points", 0),
                "btc_capture_points": window_capture.get("btc_points", 0),
                "eth_capture_points": window_capture.get("eth_points", 0),
                "data_points": record.get("data_points") or 0,
                "error": record.get("error"),
            }
        )

    payload = {
        "ts": ts_value,
        "beta_final": beta_final,
        "beta_final_raw": beta_final_raw,
        "weight_mode": weight_mode,
        "weight_mode_desc": "动态权重" if weight_mode == "dynamic" else "固定权重",
        "ema_alpha": summary.get("ema_alpha") if summary else DEFAULT_CONFIG.ema_alpha,
        "confidence": confidence,
        "sigma_final": sigma_final,
        "confidence_threshold": DEFAULT_CONFIG.correlation_threshold,
        "weight_info": weight_info,
        "stability_thresholds": DEFAULT_CONFIG.stability_thresholds,
        "configs": configs,
        "example": None,
        "latest_prices": latest_prices,
        "capture_stats": capture_stats_by_window[CAPTURE_WINDOW_HOURS],
    }
    if beta_final is not None:
        example_long = DEFAULT_CONFIG.example_notional
        payload["example"] = {
            "btc_long": example_long,
            "eth_short": example_long * beta_final,
        }
    return payload


def read_proc_memory_mb() -> tuple[float | None, float | None]:
    """Read process memory from /proc/self/status (Linux only)."""
    status_file = Path("/proc/self/status")
    if not status_file.exists():
        return None, None
    try:
        text = status_file.read_text(encoding="utf-8")
    except OSError:
        return None, None

    rss_kb = None
    vms_kb = None
    for line in text.splitlines():
        if line.startswith("VmRSS:"):
            parts = line.split()
            if len(parts) >= 2:
                try:
                    rss_kb = float(parts[1])
                except ValueError:
                    rss_kb = None
        elif line.startswith("VmSize:"):
            parts = line.split()
            if len(parts) >= 2:
                try:
                    vms_kb = float(parts[1])
                except ValueError:
                    vms_kb = None
    rss_mb = round(rss_kb / 1024.0, 2) if rss_kb is not None else None
    vms_mb = round(vms_kb / 1024.0, 2) if vms_kb is not None else None
    return rss_mb, vms_mb


def write_mem_log(
    log_path: Path,
    now: float,
    rss_mb: float | None,
    vms_mb: float | None,
    loop_ms: float,
    results: dict[str, WindowResult],
    write_status: str,
    write_error: str | None,
) -> None:
    points = {}
    for cfg in ALL_CONFIGS:
        result = results.get(cfg.name)
        points[cfg.name] = result.metrics.data_points if result and result.metrics else 0

    record = {
        "ts": now,
        "ts_iso": datetime.fromtimestamp(now, tz=TIMEZONE_CST).isoformat(),
        "rss_mb": rss_mb,
        "vms_mb": vms_mb,
        "loop_ms": round(loop_ms, 2),
        "points": points,
        "write_status": write_status,
        "write_error": write_error,
    }
    try:
        with log_path.open("a", encoding="utf-8") as fp:
            fp.write(json.dumps(record, ensure_ascii=False) + "\n")
    except OSError:
        return


def run_loop(
    ticks_db_path: Path,
    beta_db_path: Path,
    host: str,
    port: int,
    html_path: Path,
    debug: bool,
    mem_log_path: Path,
    mem_log_interval_sec: float,
    beta_retention_days: float,
    beta_cleanup_interval_sec: float,
) -> None:
    fetcher = BetaCalculator(ticks_db_path)
    calculator = WindowCalculator(fetcher)
    monitor = BetaMonitor(
        calculator,
        DEFAULT_CONFIG.stability_threshold,
        per_window_thresholds=DEFAULT_CONFIG.stability_thresholds,
    )
    blender = BetaBlender(DEFAULT_CONFIG)
    ema = ExponentialMA(DEFAULT_CONFIG.ema_alpha)
    mem_log_interval_sec = max(1.0, float(mem_log_interval_sec))
    beta_retention_seconds = (
        float(beta_retention_days) * 24 * 60 * 60
        if beta_retention_days > 0
        else None
    )
    beta_cleanup_interval_sec = max(60.0, float(beta_cleanup_interval_sec))
    mem_log_path = mem_log_path.expanduser()
    try:
        mem_log_path.parent.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass

    state = {"payload": None, "last_api_log": 0.0}
    lock = threading.Lock()
    web_url = f"http://{host}:{port}"
    thread = threading.Thread(
        target=start_web_server,
        args=(host, port, html_path, state, lock, debug),
        daemon=True,
    )
    thread.start()
    if debug:
        print(
            f"[beta-v2] web server: {web_url} (html={html_path})", file=sys.stderr)

    with Live(console=console, refresh_per_second=2, screen=True) as live:
        last_debug = 0.0
        last_results: dict[str, WindowResult] = {}
        last_weight_info = "waiting..."
        last_beta_final = None
        session_written = 0
        last_write_error = None
        last_total_rows = read_total_rows(beta_db_path)
        last_total_refresh = 0.0
        last_beta_cleanup = 0.0
        last_mem_log = 0.0
        rss_peak_mb = 0.0
        rss_mb, vms_mb = read_proc_memory_mb()
        memory_info = {
            "rss_mb": rss_mb,
            "vms_mb": vms_mb,
            "rss_peak_mb": rss_mb,
        }
        if rss_mb is not None:
            rss_peak_mb = max(rss_peak_mb, rss_mb)
        cached_payload = build_cached_payload(beta_db_path, ticks_db_path)
        if cached_payload:
            with lock:
                state["payload"] = cached_payload
        initial_layout = build_layout(
            last_results,
            last_beta_final,
            last_weight_info,
            ticks_db_path,
            beta_db_path,
            web_url,
            session_written=session_written,
            total_rows=last_total_rows,
            latest_prices=cached_payload.get("latest_prices") if cached_payload else None,
            error_message="等待数据",
            write_error=last_write_error,
            memory_info=memory_info,
        )
        live.update(initial_layout)
        while True:
            loop_start = time.time()
            try:
                now = time.time()
                write_status = "ok"
                write_error_text = None
                results = monitor.update(now)
                beta_final, weight_info, final_corr, sigma_final = blender.blend(
                    results
                )
                smooth_beta = ema.update(
                    beta_final) if beta_final is not None else None
                latest_prices = fetch_latest_prices(ticks_db_path)
                capture_windows = [
                    CAPTURE_WINDOW_HOURS,
                    *(cfg.window_hours for cfg in ALL_CONFIGS),
                ]
                capture_stats_by_window = fetch_capture_stats_by_window(
                    ticks_db_path, capture_windows, now=now
                )
                capture_stats = capture_stats_by_window[CAPTURE_WINDOW_HOURS]
                payload = build_payload(
                    results,
                    smooth_beta,
                    weight_info,
                    final_corr,
                    sigma_final,
                    latest_prices,
                    capture_stats,
                    capture_stats_by_window,
                    raw_beta_final=beta_final,
                )
                ts_iso = datetime.fromtimestamp(
                    now, tz=TIMEZONE_CST).isoformat()
                records = []
                for cfg in ALL_CONFIGS:
                    result = results.get(cfg.name)
                    metrics = result.metrics if result else None
                    updated_at = result.updated_at if result else now
                    updated_at_iso = datetime.fromtimestamp(
                        updated_at, tz=TIMEZONE_CST
                    ).isoformat()
                    records.append(
                        {
                            "ts": now,
                            "ts_iso": ts_iso,
                            "window_name": cfg.name,
                            "window_hours": cfg.window_hours,
                            "beta": metrics.beta if metrics else None,
                            "correlation": metrics.correlation if metrics else None,
                            "alpha": metrics.alpha if metrics else None,
                            "residual_std": metrics.residual_std if metrics else None,
                            "residual_mean": metrics.residual_mean
                            if metrics
                            else None,
                            "residual_latest": metrics.residual_latest
                            if metrics
                            else None,
                            "cov": metrics.cov if metrics else None,
                            "var_eth": metrics.var_eth if metrics else None,
                            "std_btc": metrics.std_btc if metrics else None,
                            "std_eth": metrics.std_eth if metrics else None,
                            "beta_std": result.beta_std if result else None,
                            "beta_stable": result.beta_stable if result else None,
                            "data_points": metrics.data_points if metrics else 0,
                            "error": result.error if result else None,
                            "updated_at": updated_at,
                            "updated_at_iso": updated_at_iso,
                            "beta_final": smooth_beta,
                            "beta_final_raw": beta_final,
                            "confidence": final_corr,
                            "sigma_final": sigma_final,
                            "weight_mode": DEFAULT_CONFIG.weight_mode,
                            "ema_alpha": DEFAULT_CONFIG.ema_alpha,
                            "weight_info": weight_info,
                            "btc_price": latest_prices.get("btc", {}).get("price")
                            if latest_prices.get("btc")
                            else None,
                            "btc_ts": latest_prices.get("btc", {}).get("ts")
                            if latest_prices.get("btc")
                            else None,
                            "eth_price": latest_prices.get("eth", {}).get("price")
                            if latest_prices.get("eth")
                            else None,
                            "eth_ts": latest_prices.get("eth", {}).get("ts")
                            if latest_prices.get("eth")
                            else None,
                        }
                )
                with lock:
                    state["payload"] = payload
                last_results = results
                last_weight_info = weight_info
                last_beta_final = smooth_beta
                try:
                    write_beta_v2(beta_db_path, records)
                    session_written += len(records)
                    last_write_error = None
                except Exception as exc:
                    write_status = "error"
                    write_error_text = str(exc)
                    last_write_error = str(exc)
                    if debug:
                        print(
                            f"[beta-v2] write_beta_v2 error: {exc}", file=sys.stderr)
                if (
                    beta_retention_seconds is not None
                    and (now - last_beta_cleanup) >= beta_cleanup_interval_sec
                ):
                    try:
                        deleted = cleanup_beta_v2(
                            beta_db_path, now - beta_retention_seconds
                        )
                        last_beta_cleanup = now
                        if debug and deleted > 0:
                            print(
                                f"[beta-v2] cleanup deleted={deleted} "
                                f"retention_days={beta_retention_days}",
                                file=sys.stderr,
                            )
                    except Exception as exc:
                        if debug:
                            print(
                                f"[beta-v2] cleanup error: {exc}", file=sys.stderr
                            )
                if (now - last_total_refresh) >= 5.0:
                    last_total_refresh = now
                    last_total_rows = read_total_rows(beta_db_path)
                rss_mb, vms_mb = read_proc_memory_mb()
                if rss_mb is not None:
                    rss_peak_mb = max(rss_peak_mb, rss_mb)
                memory_info = {
                    "rss_mb": rss_mb,
                    "vms_mb": vms_mb,
                    "rss_peak_mb": round(rss_peak_mb, 2) if rss_peak_mb > 0 else None,
                }
                loop_ms = (time.time() - loop_start) * 1000.0
                if (now - last_mem_log) >= mem_log_interval_sec:
                    last_mem_log = now
                    write_mem_log(
                        mem_log_path,
                        now,
                        rss_mb,
                        vms_mb,
                        loop_ms,
                        results,
                        write_status=write_status,
                        write_error=write_error_text,
                    )
                layout = build_layout(
                    results,
                    smooth_beta,
                    weight_info,
                    ticks_db_path,
                    beta_db_path,
                    web_url,
                    session_written=session_written,
                    total_rows=last_total_rows,
                    latest_prices=latest_prices,
                    write_error=last_write_error,
                    memory_info=memory_info,
                )
                live.update(layout)
                if debug and (now - last_debug) >= 5.0:
                    last_debug = now
                    errors = {
                        name: result.error
                        for name, result in results.items()
                        if result.error
                    }
                    print(
                        f"[beta-v2] payload updated (beta_final={beta_final}, errors={errors})",
                        file=sys.stderr,
                    )
            except Exception as exc:
                now = time.time()
                with lock:
                    state["payload"] = {"error": f"loop_error: {exc}"}
                rss_mb, vms_mb = read_proc_memory_mb()
                if rss_mb is not None:
                    rss_peak_mb = max(rss_peak_mb, rss_mb)
                memory_info = {
                    "rss_mb": rss_mb,
                    "vms_mb": vms_mb,
                    "rss_peak_mb": round(rss_peak_mb, 2) if rss_peak_mb > 0 else None,
                }
                loop_ms = (time.time() - loop_start) * 1000.0
                if (now - last_mem_log) >= mem_log_interval_sec:
                    last_mem_log = now
                    write_mem_log(
                        mem_log_path,
                        now,
                        rss_mb,
                        vms_mb,
                        loop_ms,
                        last_results,
                        write_status="loop_error",
                        write_error=str(exc),
                    )
                layout = build_layout(
                    last_results,
                    last_beta_final,
                    last_weight_info,
                    ticks_db_path,
                    beta_db_path,
                    web_url,
                    session_written=session_written,
                    total_rows=last_total_rows,
                    latest_prices=fetch_latest_prices(ticks_db_path),
                    error_message=str(exc),
                    write_error=last_write_error,
                    memory_info=memory_info,
                )
                live.update(layout)
                if debug:
                    print(f"[beta-v2] loop error: {exc}", file=sys.stderr)
            time.sleep(1)


def main() -> None:
    parser = argparse.ArgumentParser(description="Beta v2 monitor")
    parser.add_argument(
        "--ticks-db",
        "--db-path",
        dest="ticks_db",
        default=DEFAULT_DB_PATH,
        help="Ticks SQLite DB path (alias: --db-path)",
    )
    parser.add_argument(
        "--beta-db",
        default=DEFAULT_BETA_V2_DB_PATH,
        help="Beta v2 SQLite DB path",
    )
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=5888)
    parser.add_argument("--html", default="web/beta_v2.html")
    parser.add_argument(
        "--mem-log-path",
        default=str(DEFAULT_MEM_LOG_PATH),
        help="Memory log output path (JSONL)",
    )
    parser.add_argument(
        "--mem-log-interval-sec",
        type=float,
        default=DEFAULT_MEM_LOG_INTERVAL_SEC,
        help="Memory log interval seconds",
    )
    parser.add_argument(
        "--beta-retention-days",
        type=float,
        default=3.0,
        help="Persist beta_v2 rows for this many days; set 0 to disable cleanup",
    )
    parser.add_argument(
        "--beta-cleanup-interval-sec",
        type=float,
        default=3600.0,
        help="Interval for beta_v2 retention cleanup",
    )
    parser.add_argument("--debug", action="store_true",
                        help="Print debug logs")
    args = parser.parse_args()
    run_loop(
        Path(args.ticks_db),
        Path(args.beta_db),
        args.host,
        args.port,
        Path(args.html),
        args.debug,
        Path(args.mem_log_path),
        args.mem_log_interval_sec,
        args.beta_retention_days,
        args.beta_cleanup_interval_sec,
    )


if __name__ == "__main__":
    main()
