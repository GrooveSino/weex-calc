"""Weight blending for beta v2."""

from beta_v1.config import ALL_CONFIGS
from ..config import BetaV2Config
from .models import WindowResult


class BetaBlender:
    def __init__(self, config: BetaV2Config) -> None:
        self._config = config

    def blend(
        self, results: dict[str, WindowResult]
    ) -> tuple[float | None, str, float | None, float | None]:
        weights = self._calculate_weights(results)
        if self._config.weight_mode == "dynamic" and sum(weights.values()) == 0:
            weights = self._fixed_weights()
        info = self._weight_info(results, weights)
        beta_final = self._weighted_average(results, weights, field="beta")
        final_corr = self._weighted_average(results, weights, field="correlation")
        sigma_final = self._weighted_average(results, weights, field="residual_std")
        return beta_final, info, final_corr, sigma_final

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
            weight = corr_adj / eps_safe
            if result.beta_stable is False:
                weight *= self._config.unstable_weight_factor
            weights[cfg.name] = weight
        return weights

    def _weight_info(
        self, results: dict[str, WindowResult], weights: dict[str, float]
    ) -> str:
        parts = []
        total = sum(weights.values())
        for cfg in ALL_CONFIGS:
            result = results.get(cfg.name)
            weight = weights.get(cfg.name, 0.0)
            display_weight = (
                weight / total
                if (self._config.weight_mode == "dynamic" and total > 0)
                else weight
            )
            beta = result.metrics.beta if result and result.metrics else None
            label = f"{cfg.window_hours}h"
            if beta is None:
                parts.append(f"{label}: {display_weight:.2f} * N/A")
            else:
                parts.append(f"{label}: {display_weight:.2f} * {beta:.6f}")
        return " | ".join(parts)

    def _weighted_average(
        self,
        results: dict[str, WindowResult],
        weights: dict[str, float],
        field: str,
    ) -> float | None:
        total = 0.0
        weight_sum = 0.0
        for cfg in ALL_CONFIGS:
            result = results.get(cfg.name)
            if not result or not result.metrics:
                continue
            weight = weights.get(cfg.name, 0.0)
            value = getattr(result.metrics, field, None)
            if value is None:
                continue
            total += weight * value
            weight_sum += weight
        return total / weight_sum if weight_sum > 0 else None
