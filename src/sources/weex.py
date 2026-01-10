"""Weex public WebSocket ticker source."""

from __future__ import annotations

import asyncio
import json
import time
from dataclasses import dataclass

import websockets


@dataclass(frozen=True)
class Tick:
    symbol: str
    price: float
    ts: float
    source: str = "weex"


class WeexSource:
    def __init__(self, url: str, symbols: list[str]) -> None:
        self._url = url
        self._symbols = symbols
        self._channels = [f"ticker.{symbol}_SPBL" for symbol in symbols]

    async def stream(self):
        while True:
            try:
                headers = {"User-Agent": "weex-calc"}
                try:
                    connect_ctx = websockets.connect(
                        self._url,
                        additional_headers=headers,
                        ping_interval=None,
                    )
                except TypeError:
                    connect_ctx = websockets.connect(
                        self._url,
                        extra_headers=headers,
                        ping_interval=None,
                    )
                async with connect_ctx as ws:
                    for channel in self._channels:
                        await ws.send(
                            json.dumps({"event": "subscribe", "channel": channel})
                        )

                    async for raw in ws:
                        try:
                            msg = json.loads(raw)
                        except json.JSONDecodeError:
                            continue

                        if msg.get("event") == "ping":
                            await ws.send(
                                json.dumps({"event": "pong", "time": msg.get("time")})
                            )
                            continue

                        if msg.get("event") != "payload":
                            continue

                        channel = msg.get("channel", "")
                        if not channel.startswith("ticker."):
                            continue

                        data = msg.get("data") or []
                        for item in data:
                            symbol = item.get("symbol", "")
                            if symbol.endswith("_SPBL"):
                                symbol = symbol.replace("_SPBL", "")
                            if symbol not in self._symbols:
                                continue
                            last_price = item.get("lastPrice")
                            if last_price is None:
                                continue
                            try:
                                price = float(last_price)
                            except (TypeError, ValueError):
                                continue
                            yield Tick(symbol=symbol, price=price, ts=time.time())
            except Exception:
                await asyncio.sleep(1.0)
