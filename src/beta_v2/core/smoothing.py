"""EMA smoothing."""

from typing import Optional


class ExponentialMA:
    """EMA with internal state for initialization."""

    def __init__(self, alpha: float) -> None:
        self._alpha = alpha
        self._value: Optional[float] = None

    def update(self, new_value: float) -> float:
        if self._value is None:
            self._value = new_value
        else:
            self._value = self._alpha * new_value + (1 - self._alpha) * self._value
        return self._value
