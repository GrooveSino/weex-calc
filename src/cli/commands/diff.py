"""Diff command using the refactored pipeline."""
import asyncio
import os
from datetime import datetime
from pathlib import Path

import typer

from src.core.comparator import Comparator
from src.core.pipeline import Pipeline
from src.sinks.console import ConsoleSink
from src.sinks.sqlite import SQLiteSink
from src.sources.binance import BinanceSource
from src.sources.weex import WeexSource
from src.utils.config import load_env_file
from src.utils.ws import strip_proxy_env

WEEX_PUBLIC_WS_URL = "wss://ws-spot.weex.com/v2/ws/public"
BINANCE_PUBLIC_WS_URL = "wss://stream.binance.com:9443/ws"
NO_PROXY_HOSTS = "ws-spot.weex.com,stream.binance.com"

app = typer.Typer(add_completion=False)


@app.command(help="Compare Weex vs Binance and record diff.")
def run(
    symbols: str = typer.Option("BTCUSDT,ETHUSDT", "--symbols", help="Comma-separated symbols."),
    window_seconds: float = typer.Option(2.0, "--window-seconds", help="Match window (seconds)."),
    threshold_pct: float = typer.Option(0.5, "--threshold-pct", help="Large diff threshold (%)."),
    output_prefix: str = typer.Option("weex_binance_diff", "--output-prefix", help="Output file prefix."),
    db_path: Path | None = typer.Option(
        None,
        "--db-path",
        help="SQLite DB path (default: outputs/diff/<prefix>/<run_ts>/<prefix>.sqlite).",
    ),
    print_hz: float = typer.Option(0.5, "--print-hz", help="Console print rate (Hz)."),
) -> None:
    env = load_env_file(Path(__file__).resolve().parents[3] / ".env")
    weex_ws = os.getenv("WEEX_PUBLIC_WS", env.get("WEEX_PUBLIC_WS", WEEX_PUBLIC_WS_URL))
    binance_ws = os.getenv("BINANCE_PUBLIC_WS", env.get("BINANCE_PUBLIC_WS", BINANCE_PUBLIC_WS_URL))
    symbol_list = [s.strip().upper() for s in symbols.split(",") if s.strip()]

    run_prefix = None
    if db_path is None:
        run_prefix = datetime.now().strftime("%Y%m%d_%H%M%S")
        db_path = Path("outputs") / "diff" / output_prefix / run_prefix / f"{output_prefix}.sqlite"

    strip_proxy_env(NO_PROXY_HOSTS)

    weex = WeexSource(url=weex_ws, symbols=symbol_list)
    binance = BinanceSource(url=binance_ws, symbols=symbol_list)
    comparator = Comparator(window_seconds=window_seconds)
    sinks = [
        ConsoleSink(symbols=symbol_list, threshold_pct=threshold_pct, print_hz=print_hz),
        SQLiteSink(db_path=db_path, threshold_pct=threshold_pct),
    ]
    pipeline = Pipeline(sources=[weex, binance], comparator=comparator, sinks=sinks)

    try:
        asyncio.run(pipeline.run())
    except KeyboardInterrupt:
        typer.echo("stopping...")
    finally:
        pipeline.close()
        typer.echo(f"db saved: {db_path}")
