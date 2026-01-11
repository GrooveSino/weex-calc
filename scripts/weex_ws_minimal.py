#!/usr/bin/env python3
"""Minimal Weex WS ticker fetcher. Requires `pip install websockets`."""

import argparse
import asyncio
import json
import time

import websockets


WS_URL = "wss://ws-spot.weex.com/v2/ws/public"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Weex WS ticker fetcher")
    parser.add_argument(
        "--symbols",
        default="BTCUSDT",
        help="Comma-separated symbols (default: BTCUSDT)",
    )
    parser.add_argument(
        "--url",
        default=WS_URL,
        help=f"WebSocket URL (default: {WS_URL})",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print JSON lines instead of text",
    )
    return parser.parse_args()


def build_channels(symbols: list[str]) -> list[str]:
    return [f"ticker.{symbol}_SPBL" for symbol in symbols]


async def main() -> None:
    args = parse_args()
    symbols = [s.strip().upper() for s in args.symbols.split(",") if s.strip()]
    if not symbols:
        raise SystemExit("No symbols provided.")
    channels = build_channels(symbols)
    headers = {"User-Agent": "weex-calc"}
    try:
        connect_ctx = websockets.connect(
            args.url,
            additional_headers=headers,
            ping_interval=None,
        )
    except TypeError:
        connect_ctx = websockets.connect(
            args.url,
            extra_headers=headers,
            ping_interval=None,
        )
    async with connect_ctx as ws:
        for channel in channels:
            await ws.send(json.dumps({"event": "subscribe", "channel": channel}))
        print("subscribed:", ", ".join(channels), flush=True)
        async for raw in ws:
            msg = json.loads(raw)
            if msg.get("event") == "ping":
                await ws.send(json.dumps({"event": "pong", "time": msg.get("time")}))
                continue
            if msg.get("event") != "payload":
                continue
            channel = msg.get("channel", "")
            for item in msg.get("data") or []:
                symbol = item.get("symbol", channel.replace("ticker.", ""))
                last_price = item.get("lastPrice")
                if last_price is None:
                    continue
                if args.json:
                    payload = {
                        "ts": time.time(),
                        "symbol": symbol.replace("_SPBL", ""),
                        "price": last_price,
                    }
                    print(json.dumps(payload, ensure_ascii=False), flush=True)
                else:
                    clean_symbol = symbol.replace("_SPBL", "")
                    print(f"{time.strftime('%H:%M:%S')} {clean_symbol} {last_price}", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
