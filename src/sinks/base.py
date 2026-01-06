"""Sink interface."""
from typing import Protocol

from src.core.types import PriceDiff


class Sink(Protocol):
    def write(self, diff: PriceDiff, origin: str | None = None) -> None:
        """Handle a diff event."""
        raise NotImplementedError

    def flush(self) -> None:
        """Flush buffered output if any."""
        return None

    def close(self) -> None:
        """Close underlying resources."""
        return None
