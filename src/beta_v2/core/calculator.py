"""Window-level beta calculation."""

from dataclasses import dataclass
import time

import numpy as np

from beta_v1.calculator import BetaCalculator
from ..config import BetaV2Config, DEFAULT_CONFIG
from .models import BetaMetrics, WindowResult


class DataError(Exception):
    """Raised when input data is missing or invalid."""


@dataclass
class WindowCalculator:
    """Pure calculator for a single time window."""

    fetcher: BetaCalculator
    config: BetaV2Config = DEFAULT_CONFIG

    def compute(self, name: str, window_hours: float, end_ts: float) -> WindowResult:
        try:
            btc, eth = self._fetch_aligned_data(window_hours, end_ts)
            r_btc, r_eth = self._calculate_returns(btc, eth)
            stats = self._calculate_statistics(r_btc, r_eth)
            metrics = self._build_metrics(stats, len(btc))
            return WindowResult(name, window_hours, metrics, None, time.time())
        except DataError as exc:
            return WindowResult(name, window_hours, None, str(exc), time.time())

    def _fetch_aligned_data(self, window_hours: float, end_ts: float):
        btc_data, eth_data = self.fetcher.get_data(window_hours, end_ts)
        if btc_data is None or eth_data is None:
            raise DataError("no_data")
        btc_prices, eth_prices = self.fetcher.align_data(
            btc_data,
            eth_data,
            interval=self.config.resample_interval,
        )
        if btc_prices is None or eth_prices is None:
            raise DataError("align_failed")
        return btc_prices, eth_prices

    def _calculate_returns(self, btc, eth):
        r_btc = self.fetcher.calculate_log_returns(btc)
        r_eth = self.fetcher.calculate_log_returns(eth)
        if r_btc is None or r_eth is None:
            raise DataError("returns_failed")
        return r_btc, r_eth

    def _calculate_statistics(self, r_btc, r_eth) -> dict:
        cov_matrix = np.cov(r_btc, r_eth)
        cov = cov_matrix[0, 1]
        var_eth = np.var(r_eth)
        std_btc = np.std(r_btc)
        std_eth = np.std(r_eth)
        if var_eth == 0:
            raise DataError("zero_variance")
        beta = cov / var_eth
        corr = cov / (std_btc * std_eth) if (std_btc * std_eth) > 0 else 0.0
        alpha = float(np.mean(r_btc) - beta * np.mean(r_eth))
        residuals = r_btc - (alpha + beta * r_eth)
        eps_std = float(np.std(residuals))
        eps_mean = float(np.mean(residuals))
        eps_latest = float(residuals[-1]) if len(residuals) > 0 else 0.0
        return {
            "beta": beta,
            "correlation": corr,
            "alpha": alpha,
            "eps_std": eps_std,
            "eps_mean": eps_mean,
            "eps_latest": eps_latest,
            "cov": cov,
            "var_eth": var_eth,
            "std_btc": std_btc,
            "std_eth": std_eth,
        }

    def _build_metrics(self, stats: dict, data_points: int) -> BetaMetrics:
        return BetaMetrics(
            beta=stats["beta"],
            correlation=stats["correlation"],
            alpha=stats["alpha"],
            residual_std=stats["eps_std"],
            residual_mean=stats["eps_mean"],
            residual_latest=stats["eps_latest"],
            data_points=data_points,
            cov=stats["cov"],
            var_eth=stats["var_eth"],
            std_btc=stats["std_btc"],
            std_eth=stats["std_eth"],
        )
