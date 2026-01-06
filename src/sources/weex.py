"""Weex WebSocket source."""
import asyncio
import json
import time
from typing import AsyncIterator

from src.core.types import Tick
from src.utils.ws import create_ssl_context, ws_connect


WEEX_DEPTH_LEVEL = 15


class WeexParser:
    def parse(self, payload: dict) -> Tick | None:
        data_list = payload.get("data") or []
        if not data_list:
            return None
        item = data_list[0]
        symbol = self._normalize_symbol(item.get("symbol", ""))
        mid = self._calculate_mid(item.get("bids", []), item.get("asks", []))
        if mid is None:
            return None
        return Tick(symbol=symbol, price=mid, ts=time.time(), source="weex")

    def _normalize_symbol(self, symbol: str) -> str:
        return symbol.replace("_SPBL", "")

    def _calculate_mid(self, bids: list, asks: list) -> float | None:
        try:
            best_bid = max(
                (float(b["price"]) for b in bids if float(b.get("size", 0)) > 0),
                default=None,
            )
            best_ask = min(
                (float(a["price"]) for a in asks if float(a.get("size", 0)) > 0),
                default=None,
            )
        except (ValueError, KeyError, TypeError):
            return None
        if best_bid is None or best_ask is None:
            return None
        return (best_bid + best_ask) / 2.0


class WeexSource:
    def __init__(self, url: str, symbols: list[str]) -> None:
        self.url = url
        self.symbols = symbols
        self._weex_symbols = [f"{s}_SPBL" for s in symbols]
        self.parser = WeexParser()

    async def stream(self) -> AsyncIterator[Tick]:
        async for msg in self._connect():
            tick = self._parse(msg)
            if tick and tick.symbol in self.symbols:
                yield tick

    async def _connect(self) -> AsyncIterator[str]:
        ssl_context = create_ssl_context()
        headers = {"User-Agent": "weex-calc/2.0"}
        while True:
            try:
                async with ws_connect(self.url, ssl_context, extra_headers=headers, ping_interval=None) as ws:
                    await self._subscribe(ws)
                    async for msg in ws:
                        if self._is_ping(msg):
                            await ws.send(self._pong_message(msg))
                            continue
                        yield msg
            except Exception:
                await asyncio.sleep(5)

    async def _subscribe(self, ws) -> None:
        for symbol in self._weex_symbols:
            channel = f"depth.{symbol}.{WEEX_DEPTH_LEVEL}"
            await ws.send(json.dumps({"event": "subscribe", "channel": channel}, ensure_ascii=False))

    def _is_ping(self, msg: str) -> bool:
        try:
            payload = json.loads(msg)
        except json.JSONDecodeError:
            return False
        return payload.get("event") == "ping"

    def _pong_message(self, msg: str) -> str:
        payload = json.loads(msg)
        return json.dumps({"event": "pong", "time": payload.get("time")}, ensure_ascii=False)

    def _parse(self, msg: str) -> Tick | None:
        try:
            payload = json.loads(msg)
        except json.JSONDecodeError:
            return None
        if payload.get("event") in ("subscribed", "unsubscribed", "error", "connected"):
            return None
        if payload.get("event") != "payload":
            return None
        return self.parser.parse(payload)
