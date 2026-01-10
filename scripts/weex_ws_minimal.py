#!/usr/bin/env python3
"""Minimal Weex WS ticker fetcher (BTC/ETH). Requires `pip install websockets`."""

import asyncio
import json
import time

import websockets


WS_URL = "wss://ws-spot.weex.com/v2/ws/public"
CHANNELS = ["ticker.BTCUSDT_SPBL", "ticker.ETHUSDT_SPBL"]


async def main() -> None:
    headers = {"User-Agent": "weex-calc"}
    try:
        connect_ctx = websockets.connect(
            WS_URL,
            additional_headers=headers,
            ping_interval=None,
        )
    except TypeError:
        connect_ctx = websockets.connect(
            WS_URL,
            extra_headers=headers,
            ping_interval=None,
        )
    async with connect_ctx as ws:
        for channel in CHANNELS:
            await ws.send(json.dumps({"event": "subscribe", "channel": channel}))
        print("subscribed:", ", ".join(CHANNELS))
        async for raw in ws:
            msg = json.loads(raw)
            if msg.get("event") == "ping":
                await ws.send(json.dumps({"event": "pong", "time": msg.get("time")}))
                continue
            if msg.get("event") != "payload":
                continue
            channel = msg.get("channel", "")
            data = (msg.get("data") or [{}])[0]
            symbol = data.get("symbol", channel.replace("ticker.", ""))
            last_price = data.get("lastPrice")
            if last_price is None:
                continue
            print(f"{time.strftime('%H:%M:%S')} {symbol} {last_price}")


if __name__ == "__main__":
    asyncio.run(main())
