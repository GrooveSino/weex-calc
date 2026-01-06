"""Pipeline to connect sources, comparator, and sinks."""
import asyncio
from collections import defaultdict
from typing import Iterable

from src.core.comparator import Comparator
from src.core.types import Tick
from src.sources.base import Source
from src.sinks.base import Sink


class Pipeline:
    def __init__(self, sources: Iterable[Source], comparator: Comparator, sinks: Iterable[Sink]) -> None:
        self.sources = list(sources)
        self.comparator = comparator
        self.sinks = list(sinks)
        self._latest: dict[str, dict[str, Tick]] = defaultdict(dict)

    async def run(self) -> None:
        tasks = [asyncio.create_task(self._consume(source)) for source in self.sources]
        try:
            await asyncio.gather(*tasks)
        finally:
            for task in tasks:
                if not task.done():
                    task.cancel()

    def close(self) -> None:
        for sink in self.sinks:
            sink.flush()
            sink.close()

    async def _consume(self, source: Source) -> None:
        async for tick in source.stream():
            await self._handle_tick(tick)

    async def _handle_tick(self, tick: Tick) -> None:
        latest_for_symbol = self._latest[tick.symbol]
        latest_for_symbol[tick.source] = tick
        for other_source, other_tick in latest_for_symbol.items():
            if other_source == tick.source:
                continue
            if tick.source == "weex" and other_source == "binance":
                diff = self.comparator.compare(tick, other_tick)
            elif tick.source == "binance" and other_source == "weex":
                diff = self.comparator.compare(other_tick, tick)
            else:
                diff = self.comparator.compare(tick, other_tick)
            if not diff:
                continue
            for sink in self.sinks:
                sink.write(diff, origin=tick.source)
