"""Source interface."""
from typing import AsyncIterator, Protocol

from src.core.types import Tick


class Source(Protocol):
    async def stream(self) -> AsyncIterator[Tick]:
        """Yield ticks as they arrive."""
        raise NotImplementedError
