"""Core immutable data types."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Tick:
    """Normalized price tick from any source."""
    symbol: str
    price: float
    ts: float
    source: str


@dataclass(frozen=True)
class PriceDiff:
    """Price difference between two ticks."""
    symbol: str
    ts: float
    price_a: float
    price_b: float
    diff_abs: float
    diff_pct: float
    time_delta: float
