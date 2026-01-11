"""Core models for beta v2."""

from dataclasses import dataclass, field
from typing import Optional

import numpy as np


@dataclass(frozen=True)
class BetaMetrics:
    """Single-window beta statistics."""

    beta: float
    correlation: float
    alpha: float
    residual_std: float
    residual_mean: float
    residual_latest: float
    data_points: int
    cov: float
    var_eth: float
    std_btc: float
    std_eth: float

    def is_reliable(self, threshold: float) -> bool:
        return self.correlation >= threshold


@dataclass
class BetaHistory:
    """History of beta values for stability checks."""

    values: list[float] = field(default_factory=list)
    max_size: int = 10

    def append(self, beta: float) -> None:
        self.values.append(beta)
        if len(self.values) > self.max_size:
            self.values.pop(0)

    def recent_std(self, n: int = 3) -> Optional[float]:
        if len(self.values) < n:
            return None
        return float(np.std(self.values[-n:]))

    def is_stable(self, threshold: float, n: int = 3) -> Optional[bool]:
        std = self.recent_std(n)
        if std is None:
            return None
        avg = float(np.mean(self.values[-n:]))
        return (std / abs(avg)) < threshold if avg != 0 else False


@dataclass
class WindowResult:
    """Per-window result with error and stability metadata."""

    name: str
    window_hours: float
    metrics: Optional[BetaMetrics]
    error: Optional[str]
    updated_at: float
    beta_std: Optional[float] = None
    beta_stable: Optional[bool] = None
