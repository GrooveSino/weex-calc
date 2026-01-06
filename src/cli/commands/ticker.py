"""Ticker command for live ticks."""
import asyncio
import os
import time
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from src.sources.binance import BinanceSource
from src.sources.weex import WeexSource
from src.utils.config import load_env_file
from src.utils.ws import should_print, strip_proxy_env

WEEX_PUBLIC_WS_URL = "wss://ws-spot.weex.com/v2/ws/public"
BINANCE_PUBLIC_WS_URL = "wss://stream.binance.com:9443/ws"
NO_PROXY_HOSTS = "ws-spot.weex.com,stream.binance.com"

app = typer.Typer(add_completion=False)
console = Console()


@app.command(help="Show live ticks from Weex and Binance.")
def run(
    symbols: str = typer.Option("BTCUSDT,ETHUSDT", "--symbols", help="Comma-separated symbols."),
    print_hz: float = typer.Option(1.0, "--print-hz", help="Console print rate (Hz)."),
) -> None:
    env = load_env_file(Path(__file__).resolve().parents[3] / ".env")
    weex_ws = os.getenv("WEEX_PUBLIC_WS", env.get("WEEX_PUBLIC_WS", WEEX_PUBLIC_WS_URL))
    binance_ws = os.getenv("BINANCE_PUBLIC_WS", env.get("BINANCE_PUBLIC_WS", BINANCE_PUBLIC_WS_URL))
    symbol_list = [s.strip().upper() for s in symbols.split(",") if s.strip()]

    strip_proxy_env(NO_PROXY_HOSTS)

    weex = WeexSource(url=weex_ws, symbols=symbol_list)
    binance = BinanceSource(url=binance_ws, symbols=symbol_list)

    latest: dict[str, dict[str, float]] = {"weex": {}, "binance": {}}
    last_print = 0.0
    interval = 0.0 if print_hz <= 0 else 1.0 / print_hz

    async def consume(source_name: str, source):
        nonlocal last_print
        async for tick in source.stream():
            latest[source_name][tick.symbol] = tick.price
            if not should_print(last_print, interval):
                continue
            last_print = time.time()
            table = Table(title="Live Ticks", show_header=True, header_style="bold cyan")
            table.add_column("Symbol", style="bold white")
            table.add_column("Weex", justify="right")
            table.add_column("Binance", justify="right")
            for symbol in symbol_list:
                table.add_row(
                    symbol,
                    "" if symbol not in latest["weex"] else f"{latest['weex'][symbol]:.8f}",
                    "" if symbol not in latest["binance"] else f"{latest['binance'][symbol]:.8f}",
                )
            console.print(table)

    async def runner() -> None:
        await asyncio.gather(
            consume("weex", weex),
            consume("binance", binance),
        )

    try:
        asyncio.run(runner())
    except KeyboardInterrupt:
        typer.echo("stopping...")
