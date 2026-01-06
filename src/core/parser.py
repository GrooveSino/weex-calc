"""Parser interface for exchange payloads."""
from typing import Protocol

from src.core.types import Tick


class Parser(Protocol):
    def parse(self, payload: dict) -> Tick | None:
        """Parse a raw payload into a Tick if possible."""
        raise NotImplementedError
