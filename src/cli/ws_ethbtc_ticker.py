#!/usr/bin/env python3
import asyncio
import json
import os
import random
import time
from dataclasses import dataclass
from pathlib import Path

from rich.console import Console
from rich.table import Table
import typer

from src.core import (
    create_ssl_context,
    interval_from_hz,
    load_env_file,
    should_print,
    strip_proxy_env,
    ws_connect,
)

WEEX_PUBLIC_WS_URL = "wss://ws-spot.weex.com/v2/ws/public"
BINANCE_PUBLIC_WS_URL = "wss://stream.binance.com:9443/ws"
DEFAULT_WEEX_SYMBOL = "ETHBTC_SPBL"
DEFAULT_BINANCE_SYMBOL = "ETHBTC"
DEFAULT_CHANNEL = "ticker"
NO_PROXY_HOSTS = "ws-spot.weex.com,stream.binance.com"

console = Console()
app = typer.Typer(add_completion=False)


@dataclass
class Provider:
    name: str
    ws_url: str
    channel: str
    extra_headers: dict

    def subscribe_message(self) -> dict:
        raise NotImplementedError

    def is_ping(self, data: dict) -> bool:
        return False

    def pong_message(self, data: dict) -> dict:
        return {}

    def is_payload(self, data: dict) -> bool:
        return False

    def is_info(self, data: dict) -> bool:
        return False

    def parse_payload(self, data: dict) -> dict:
        raise NotImplementedError


class WeexProvider(Provider):
    def subscribe_message(self) -> dict:
        return {"event": "subscribe", "channel": self.channel}

    def is_ping(self, data: dict) -> bool:
        return data.get("event") == "ping"

    def pong_message(self, data: dict) -> dict:
        return {"event": "pong", "time": data.get("time")}

    def is_payload(self, data: dict) -> bool:
        return data.get("event") == "payload"

    def is_info(self, data: dict) -> bool:
        return data.get("event") in ("subscribed", "unsubscribed", "error", "connected")

    def parse_payload(self, data: dict) -> dict:
        payload = data.get("data") or []
        if not payload:
            return {}
        item = payload[0]
        return {
            "symbol": item.get("symbol"),
            "last": item.get("lastPrice"),
            "high": item.get("high"),
            "low": item.get("low"),
            "change": item.get("priceChange"),
            "change_pct": item.get("priceChangePercent"),
            "trades": item.get("trades"),
            "size": item.get("size"),
            "value": item.get("value"),
        }


class BinanceProvider(Provider):
    def subscribe_message(self) -> dict:
        return {"method": "SUBSCRIBE", "params": [self.channel], "id": 1}

    def is_payload(self, data: dict) -> bool:
        return data.get("e") in ("bookTicker", "24hrTicker") or "s" in data

    def is_info(self, data: dict) -> bool:
        return "result" in data or "id" in data

    def parse_payload(self, data: dict) -> dict:
        return {
            "symbol": data.get("s"),
            "bid": data.get("b"),
            "bid_qty": data.get("B"),
            "ask": data.get("a"),
            "ask_qty": data.get("A"),
            "update_id": data.get("u"),
        }


def print_payload(provider: Provider, payload: dict) -> None:
    table = Table(title=f"{provider.name.upper()} ticker", show_header=True, header_style="bold cyan")
    table.add_column("Field")
    table.add_column("Value", overflow="fold")
    for key, value in payload.items():
        table.add_row(str(key), "" if value is None else str(value))
    console.print(table)


async def run_once(provider: Provider, print_hz: float) -> None:
    ssl_context = create_ssl_context()
    async with ws_connect(provider.ws_url, ssl_context, extra_headers=provider.extra_headers, ping_interval=None) as ws:
        await ws.send(json.dumps(provider.subscribe_message(), ensure_ascii=False))

        last_print = 0.0
        while True:
            msg = await ws.recv()
            try:
                data = json.loads(msg)
            except json.JSONDecodeError:
                continue

            if provider.is_ping(data):
                await ws.send(json.dumps(provider.pong_message(data), ensure_ascii=False))
                continue

            if provider.is_info(data):
                console.print(f"[yellow]{provider.name} info[/yellow]: {json.dumps(data, ensure_ascii=False)}")
                continue

            if provider.is_payload(data):
                interval = interval_from_hz(print_hz)
                if should_print(last_print, interval):
                    parsed = provider.parse_payload(data)
                    if parsed:
                        print_payload(provider, parsed)
                    else:
                        console.print(
                            f"[yellow]{provider.name} raw[/yellow]: {json.dumps(data, ensure_ascii=False)}"
                        )
                    last_print = time.time()


def build_providers(
    use_weex: bool,
    use_binance: bool,
    weex_symbol: str,
    binance_symbol: str,
    env: dict,
) -> list:
    providers = []
    weex_ws = os.getenv("WEEX_PUBLIC_WS", env.get("WEEX_PUBLIC_WS", WEEX_PUBLIC_WS_URL))
    binance_ws = os.getenv("WEEX_PUBLIC_WS", env.get("WEEX_PUBLIC_WS", BINANCE_PUBLIC_WS_URL))

    if use_binance:
        symbol_norm = binance_symbol.strip().lower().replace("_", "").replace("-", "")
        channel = f"{symbol_norm}@bookTicker"
        providers.append(
            BinanceProvider(
                name="binance",
                ws_url=binance_ws,
                channel=channel,
                extra_headers={},
            )
        )

    if use_weex:
        channel = f"{DEFAULT_CHANNEL}.{weex_symbol}"
        providers.append(
            WeexProvider(
                name="weex",
                ws_url=weex_ws,
                channel=channel,
                extra_headers={"User-Agent": "weex-calc/1.0"},
            )
        )

    return providers


@app.command(help="Stream ETH/BTC ticker data from Weex or Binance.")
def run(
    source: str = typer.Option(
        "weex",
        "--source",
        help="Data source: weex, binance, or both.",
    ),
    binance_symbol: str = typer.Option(DEFAULT_BINANCE_SYMBOL, "--binance-symbol", help="Binance symbol."),
    print_hz: float = typer.Option(2.0, "--print-hz", help="Max print frequency (Hz)."),
) -> None:
    source_norm = source.strip().lower()
    if source_norm not in ("weex", "binance", "both"):
        raise typer.BadParameter("source must be one of: weex, binance, both.")

    env = load_env_file(Path(__file__).resolve().parents[2] / ".env")
    effective_print_hz = float(os.getenv("WEEX_PRINT_HZ", env.get("WEEX_PRINT_HZ", str(print_hz))))
    providers = build_providers(
        use_weex=source_norm in ("weex", "both"),
        use_binance=source_norm in ("binance", "both"),
        weex_symbol=DEFAULT_WEEX_SYMBOL,
        binance_symbol=binance_symbol,
        env=env,
    )

    strip_proxy_env(NO_PROXY_HOSTS)

    async def runner() -> None:
        async def run_provider(provider: Provider) -> None:
            while True:
                reconnect_after = random.randint(3 * 3600, 5 * 3600)
                try:
                    await asyncio.wait_for(run_once(provider, effective_print_hz), timeout=reconnect_after)
                except Exception as exc:
                    console.print(f"[red]{provider.name} connection error[/red]: {exc}")
                    await asyncio.sleep(5)

        await asyncio.gather(*(run_provider(p) for p in providers))

    asyncio.run(runner())


if __name__ == "__main__":
    app()
