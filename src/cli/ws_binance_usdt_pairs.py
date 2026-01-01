#!/usr/bin/env python3
import asyncio
import json
import os
import random
import time
from pathlib import Path

from rich.console import Console
from rich.table import Table
import typer

from src.core import create_ssl_context, interval_from_hz, load_env_file, should_print, strip_proxy_env, ws_connect

BINANCE_PUBLIC_WS_URL = "wss://stream.binance.com:9443/ws"
DEFAULT_SYMBOLS = ["BTCUSDT", "ETHUSDT"]
NO_PROXY_HOSTS = "stream.binance.com"

console = Console()
app = typer.Typer(add_completion=False)


def format_cell(value: object) -> str:
    return "" if value is None else str(value)


def print_payloads(latest: dict) -> None:
    table = Table(title="BINANCE BookTicker (BTCUSDT / ETHUSDT)", show_header=True, header_style="bold cyan")
    table.add_column("Field", style="bold white")
    table.add_column("BTCUSDT", style="bold green")
    table.add_column("ETHUSDT", style="bold magenta")
    fields = ["bid", "bid_qty", "ask", "ask_qty", "update_id"]
    btc = latest.get("BTCUSDT", {})
    eth = latest.get("ETHUSDT", {})
    for field in fields:
        table.add_row(field, format_cell(btc.get(field)), format_cell(eth.get(field)))
    console.print(table)


def parse_book_ticker(data: dict) -> dict:
    return {
        "symbol": data.get("s"),
        "bid": data.get("b"),
        "bid_qty": data.get("B"),
        "ask": data.get("a"),
        "ask_qty": data.get("A"),
        "update_id": data.get("u"),
    }


async def run_once(ws_url: str, symbols: list, print_hz: float) -> None:
    ssl_context = create_ssl_context()
    async with ws_connect(ws_url, ssl_context, ping_interval=None) as ws:
        for symbol in symbols:
            channel = f"{symbol.lower()}@bookTicker"
            await ws.send(json.dumps({"method": "SUBSCRIBE", "params": [channel], "id": 1}))

        last_print = {symbol: 0.0 for symbol in symbols}
        latest = {}
        while True:
            msg = await ws.recv()
            try:
                payload = json.loads(msg)
            except json.JSONDecodeError:
                continue

            if "result" in payload or "id" in payload:
                console.print(f"[yellow]binance info[/yellow]: {json.dumps(payload, ensure_ascii=False)}")
                continue

            if payload.get("s") not in symbols:
                continue

            item = parse_book_ticker(payload)
            symbol = item.get("symbol")
            if symbol not in last_print:
                continue

            interval = interval_from_hz(print_hz)
            if should_print(last_print[symbol], interval):
                latest[symbol] = item
                if all(s in latest for s in symbols):
                    print_payloads(latest)
                last_print[symbol] = time.time()


@app.command(help="Stream BTCUSDT and ETHUSDT book ticker data from Binance.")
def run(
    symbols: str = typer.Option(
        ",".join(DEFAULT_SYMBOLS),
        "--symbols",
        help="Comma-separated symbols (default: BTCUSDT,ETHUSDT).",
    ),
    print_hz: float = typer.Option(2.0, "--print-hz", help="Max print frequency (Hz)."),
) -> None:
    env = load_env_file(Path(__file__).resolve().parents[2] / ".env")
    ws_url = os.getenv("BINANCE_PUBLIC_WS", env.get("BINANCE_PUBLIC_WS", BINANCE_PUBLIC_WS_URL))

    symbol_list = [s.strip().upper() for s in symbols.split(",") if s.strip()]
    if not symbol_list:
        raise typer.BadParameter("symbols cannot be empty")

    strip_proxy_env(NO_PROXY_HOSTS)

    async def runner() -> None:
        while True:
            reconnect_after = random.randint(3 * 3600, 5 * 3600)
            try:
                await asyncio.wait_for(run_once(ws_url, symbol_list, print_hz), timeout=reconnect_after)
            except Exception as exc:
                console.print(f"[red]binance connection error[/red]: {exc}")
                await asyncio.sleep(5)

    asyncio.run(runner())


if __name__ == "__main__":
    app()
