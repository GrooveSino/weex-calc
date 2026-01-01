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

WEEX_PUBLIC_WS_URL = "wss://ws-spot.weex.com/v2/ws/public"
DEFAULT_SYMBOLS = ["BTCUSDT_SPBL", "ETHUSDT_SPBL"]
NO_PROXY_HOSTS = "ws-spot.weex.com"

console = Console()
app = typer.Typer(add_completion=False)


def format_cell(value: object) -> str:
    return "" if value is None else str(value)


def print_payloads(latest: dict) -> None:
    table = Table(title="WEEX Ticker (BTCUSDT / ETHUSDT)", show_header=True, header_style="bold cyan")
    table.add_column("Field", style="bold white")
    table.add_column("BTCUSDT", style="bold green")
    table.add_column("ETHUSDT", style="bold magenta")
    fields = [
        "lastPrice",
        "priceChange",
        "priceChangePercent",
        "high",
        "low",
        "trades",
        "size",
        "value",
    ]
    btc = latest.get("BTCUSDT_SPBL", {})
    eth = latest.get("ETHUSDT_SPBL", {})
    for field in fields:
        table.add_row(field, format_cell(btc.get(field)), format_cell(eth.get(field)))
    console.print(table)


async def run_once(ws_url: str, symbols: list, print_hz: float) -> None:
    ssl_context = create_ssl_context()
    headers = {"User-Agent": "weex-calc/1.0"}
    async with ws_connect(ws_url, ssl_context, extra_headers=headers, ping_interval=None) as ws:
        for symbol in symbols:
            channel = f"ticker.{symbol}"
            await ws.send(json.dumps({"event": "subscribe", "channel": channel}, ensure_ascii=False))

        last_print = {symbol: 0.0 for symbol in symbols}
        latest = {}
        while True:
            msg = await ws.recv()
            try:
                payload = json.loads(msg)
            except json.JSONDecodeError:
                continue

            if payload.get("event") == "ping":
                await ws.send(json.dumps({"event": "pong", "time": payload.get("time")}, ensure_ascii=False))
                continue

            if payload.get("event") in ("subscribed", "unsubscribed", "error", "connected"):
                console.print(f"[yellow]weex info[/yellow]: {json.dumps(payload, ensure_ascii=False)}")
                continue

            if payload.get("event") != "payload":
                continue

            data_list = payload.get("data") or []
            if not data_list:
                continue
            item = data_list[0]
            symbol = item.get("symbol")
            if symbol not in last_print:
                continue

            interval = interval_from_hz(print_hz)
            if should_print(last_print[symbol], interval):
                latest[symbol] = item
                if all(s in latest for s in symbols):
                    print_payloads(latest)
                last_print[symbol] = time.time()


@app.command(help="Stream BTCUSDT and ETHUSDT ticker data from Weex.")
def run(
    symbols: str = typer.Option(
        ",".join(DEFAULT_SYMBOLS),
        "--symbols",
        help="Comma-separated symbols (default: BTCUSDT_SPBL,ETHUSDT_SPBL).",
    ),
    print_hz: float = typer.Option(2.0, "--print-hz", help="Max print frequency (Hz)."),
) -> None:
    env = load_env_file(Path(__file__).resolve().parents[2] / ".env")
    ws_url = os.getenv("WEEX_PUBLIC_WS", env.get("WEEX_PUBLIC_WS", WEEX_PUBLIC_WS_URL))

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
                console.print(f"[red]weex connection error[/red]: {exc}")
                await asyncio.sleep(5)

    asyncio.run(runner())


if __name__ == "__main__":
    app()
