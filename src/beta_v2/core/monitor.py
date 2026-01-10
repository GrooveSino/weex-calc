"""Stateful beta monitor."""

from src.beta_v1.config import ALL_CONFIGS
from src.beta_v2.core.calculator import WindowCalculator
from src.beta_v2.core.models import BetaHistory, WindowResult


class BetaMonitor:
    """Update window results on schedule and track stability."""

    def __init__(
        self,
        calculator: WindowCalculator,
        stability_threshold: float,
        per_window_thresholds: dict[str, float] | None = None,
    ) -> None:
        self._calculator = calculator
        self._stability_threshold = stability_threshold
        self._per_window_thresholds = per_window_thresholds or {}
        self._cache: dict[str, WindowResult] = {}
        self._last_update: dict[str, float] = {cfg.name: 0.0 for cfg in ALL_CONFIGS}
        self._histories: dict[str, BetaHistory] = {
            cfg.name: BetaHistory() for cfg in ALL_CONFIGS
        }

    def update(self, now: float) -> dict[str, WindowResult]:
        for cfg in ALL_CONFIGS:
            if self._should_update(cfg.name, cfg.refresh_interval, now):
                result = self._calculator.compute(cfg.name, cfg.window_hours, now)
                if result.metrics:
                    history = self._histories[cfg.name]
                    history.append(result.metrics.beta)
                    result.beta_std = history.recent_std()
                    threshold = self._per_window_thresholds.get(
                        cfg.name, self._stability_threshold
                    )
                    result.beta_stable = history.is_stable(threshold)
                self._cache[cfg.name] = result
                self._last_update[cfg.name] = now
        return dict(self._cache)

    def _should_update(self, name: str, interval: float, now: float) -> bool:
        last_ts = self._last_update.get(name, 0.0)
        return (now - last_ts) >= interval
