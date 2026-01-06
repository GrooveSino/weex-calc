"""Binance WebSocket source."""
import asyncio
import json
import time
from typing import AsyncIterator

from src.core.types import Tick
from src.utils.ws import create_ssl_context, ws_connect


class BinanceParser:
    def parse(self, payload: dict) -> Tick | None:
        symbol = payload.get("s")
        bid = payload.get("b")
        ask = payload.get("a")
        try:
            bid_val = float(bid)
            ask_val = float(ask)
        except (TypeError, ValueError):
            return None
        mid = (bid_val + ask_val) / 2.0
        return Tick(symbol=symbol, price=mid, ts=time.time(), source="binance")


class BinanceSource:
    def __init__(self, url: str, symbols: list[str]) -> None:
        self.url = url
        self.symbols = symbols
        self.parser = BinanceParser()

    async def stream(self) -> AsyncIterator[Tick]:
        async for msg in self._connect():
            tick = self._parse(msg)
            if tick and tick.symbol in self.symbols:
                yield tick

    async def _connect(self) -> AsyncIterator[str]:
        ssl_context = create_ssl_context()
        while True:
            try:
                async with ws_connect(self.url, ssl_context, ping_interval=None) as ws:
                    await self._subscribe(ws)
                    async for msg in ws:
                        yield msg
            except Exception:
                await asyncio.sleep(5)

    async def _subscribe(self, ws) -> None:
        for symbol in self.symbols:
            channel = f"{symbol.lower()}@bookTicker"
            await ws.send(json.dumps({"method": "SUBSCRIBE", "params": [channel], "id": 1}))

    def _parse(self, msg: str) -> Tick | None:
        try:
            payload = json.loads(msg)
        except json.JSONDecodeError:
            return None
        if "result" in payload or "id" in payload:
            return None
        if payload.get("s") not in self.symbols:
            return None
        return self.parser.parse(payload)
