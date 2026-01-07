"""Weight blending for beta v2."""
from src.beta_monitor.config import ALL_CONFIGS
from src.beta_v2.config import BetaV2Config
from src.beta_v2.models import WindowResult


class BetaBlender:
    def __init__(self, config: BetaV2Config) -> None:
        self._config = config

    def blend(self, results: dict[str, WindowResult]) -> tuple[float | None, str, float | None]:
        weights = self._calculate_weights(results)
        info = self._weight_info(results, weights)
        beta_final = self._weighted_average(results, weights)
        final_corr = self._weighted_correlation(results, weights)
        return beta_final, info, final_corr

    def _calculate_weights(self, results: dict[str, WindowResult]) -> dict[str, float]:
        if self._config.weight_mode == "dynamic":
            return self._dynamic_weights(results)
        return self._fixed_weights()

    def _fixed_weights(self) -> dict[str, float]:
        weights: dict[str, float] = {}
        for cfg in ALL_CONFIGS:
            weights[cfg.name] = self._config.fixed_weights.get(cfg.window_hours, 0.0)
        return weights

    def _dynamic_weights(self, results: dict[str, WindowResult]) -> dict[str, float]:
        weights: dict[str, float] = {}
        for cfg in ALL_CONFIGS:
            result = results.get(cfg.name)
            if not result or not result.metrics:
                weights[cfg.name] = 0.0
                continue
            m = result.metrics
            corr_adj = max(0.0, m.correlation - self._config.dynamic_corr_floor)
            eps_safe = max(m.residual_std, self._config.dynamic_eps_floor)
            weights[cfg.name] = corr_adj / eps_safe
        return weights

    def _weight_info(self, results: dict[str, WindowResult], weights: dict[str, float]) -> str:
        parts = []
        total = sum(weights.values())
        for cfg in ALL_CONFIGS:
            result = results.get(cfg.name)
            weight = weights.get(cfg.name, 0.0)
            display_weight = weight / total if (self._config.weight_mode == "dynamic" and total > 0) else weight
            beta = result.metrics.beta if result and result.metrics else None
            label = f"{cfg.window_hours}h"
            if beta is None:
                parts.append(f"{label}: {display_weight:.2f} * N/A")
            else:
                parts.append(f"{label}: {display_weight:.2f} * {beta:.6f}")
        return " | ".join(parts)

    def _weighted_average(self, results: dict[str, WindowResult], weights: dict[str, float]) -> float | None:
        total = 0.0
        weight_sum = 0.0
        for cfg in ALL_CONFIGS:
            result = results.get(cfg.name)
            if not result or not result.metrics:
                continue
            weight = weights.get(cfg.name, 0.0)
            total += weight * result.metrics.beta
            weight_sum += weight
        return total / weight_sum if weight_sum > 0 else None

    def _weighted_correlation(self, results: dict[str, WindowResult], weights: dict[str, float]) -> float | None:
        total = 0.0
        weight_sum = 0.0
        for cfg in ALL_CONFIGS:
            result = results.get(cfg.name)
            if not result or not result.metrics:
                continue
            weight = weights.get(cfg.name, 0.0)
            total += weight * result.metrics.correlation
            weight_sum += weight
        return total / weight_sum if weight_sum > 0 else None
