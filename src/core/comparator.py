"""Price diff computation."""
from src.core.types import PriceDiff, Tick


class Comparator:
    def __init__(self, window_seconds: float) -> None:
        self.window_seconds = window_seconds

    def compare(self, tick_a: Tick, tick_b: Tick) -> PriceDiff | None:
        if tick_a.symbol != tick_b.symbol:
            return None
        time_delta = abs(tick_a.ts - tick_b.ts)
        if self.window_seconds > 0 and time_delta > self.window_seconds:
            return None
        diff_abs = tick_a.price - tick_b.price
        diff_pct = (diff_abs / tick_b.price) * 100.0 if tick_b.price else 0.0
        return PriceDiff(
            symbol=tick_a.symbol,
            ts=tick_a.ts,
            price_a=tick_a.price,
            price_b=tick_b.price,
            diff_abs=diff_abs,
            diff_pct=diff_pct,
            time_delta=time_delta,
        )
