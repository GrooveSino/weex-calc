#!/usr/bin/env python3
"""Beta v2 monitor (OLS + frequency blending)."""

import argparse
import threading
import time
from datetime import datetime
from pathlib import Path
import sys

from rich.live import Live

from src.beta_v1.calculator import BetaCalculator
from src.beta_v1.config import ALL_CONFIGS, DEFAULT_DB_PATH, TIMEZONE_CST
from src.beta_v2.core.blending import BetaBlender
from src.beta_v2.core.calculator import WindowCalculator
from src.beta_v2.config import DEFAULT_CONFIG
from src.beta_v2.core.monitor import BetaMonitor
from src.beta_v2.core.models import WindowResult
from src.beta_v2.data.payload import build_payload
from src.beta_v2.data.prices import fetch_latest_prices
from src.beta_v2.core.smoothing import ExponentialMA
from src.beta_v2.ui.tui import build_layout, console
from src.beta_v2.services.webserver import start_web_server
from src.beta_v2.data.storage import write_beta_v2


def run_loop(db_path: Path, host: str, port: int, html_path: Path, debug: bool) -> None:
    fetcher = BetaCalculator(db_path)
    calculator = WindowCalculator(fetcher)
    monitor = BetaMonitor(
        calculator,
        DEFAULT_CONFIG.stability_threshold,
        per_window_thresholds=DEFAULT_CONFIG.stability_thresholds,
    )
    blender = BetaBlender(DEFAULT_CONFIG)
    ema = ExponentialMA(DEFAULT_CONFIG.ema_alpha)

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
        print(f"[beta-v2] web server: {web_url} (html={html_path})", file=sys.stderr)

    with Live(console=console, refresh_per_second=2, screen=True) as live:
        last_debug = 0.0
        last_results: dict[str, WindowResult] = {}
        last_weight_info = "waiting..."
        last_beta_final = None
        initial_layout = build_layout(
            last_results,
            last_beta_final,
            last_weight_info,
            db_path,
            web_url,
            latest_prices=None,
            error_message="等待数据",
        )
        live.update(initial_layout)
        while True:
            try:
                now = time.time()
                results = monitor.update(now)
                beta_final, weight_info, final_corr, sigma_final = blender.blend(
                    results
                )
                smooth_beta = ema.update(beta_final) if beta_final is not None else None
                latest_prices = fetch_latest_prices(db_path)
                payload = build_payload(
                    results,
                    smooth_beta,
                    weight_info,
                    final_corr,
                    sigma_final,
                    latest_prices,
                    raw_beta_final=beta_final,
                )
                ts_iso = datetime.fromtimestamp(now, tz=TIMEZONE_CST).isoformat()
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
                layout = build_layout(
                    results,
                    smooth_beta,
                    weight_info,
                    db_path,
                    web_url,
                    latest_prices=latest_prices,
                )
                live.update(layout)
                last_results = results
                last_weight_info = weight_info
                last_beta_final = smooth_beta
                try:
                    write_beta_v2(db_path, records)
                except Exception as exc:
                    if debug:
                        print(f"[beta-v2] write_beta_v2 error: {exc}", file=sys.stderr)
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
                with lock:
                    state["payload"] = {"error": f"loop_error: {exc}"}
                layout = build_layout(
                    last_results,
                    last_beta_final,
                    last_weight_info,
                    db_path,
                    web_url,
                    latest_prices=fetch_latest_prices(db_path),
                    error_message=str(exc),
                )
                live.update(layout)
                if debug:
                    print(f"[beta-v2] loop error: {exc}", file=sys.stderr)
            time.sleep(1)


def main() -> None:
    parser = argparse.ArgumentParser(description="Beta v2 monitor")
    parser.add_argument("--db-path", default=DEFAULT_DB_PATH)
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=5888)
    parser.add_argument("--html", default="web/beta_v2.html")
    parser.add_argument("--debug", action="store_true", help="Print debug logs")
    args = parser.parse_args()
    run_loop(Path(args.db_path), args.host, args.port, Path(args.html), args.debug)


if __name__ == "__main__":
    main()
