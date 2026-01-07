"""Payload assembly for beta v2."""
import time

from src.beta_v1.config import ALL_CONFIGS
from src.beta_v2.config import DEFAULT_CONFIG
from src.beta_v2.models import WindowResult


def build_payload(
    results: dict[str, WindowResult],
    beta_final: float | None,
    weight_info: str,
    final_corr: float | None,
    latest_prices: dict,
    raw_beta_final: float | None,
) -> dict:
    payload = {
        "ts": time.time(),
        "beta_final": beta_final,
        "beta_final_raw": raw_beta_final,
        "weight_mode": DEFAULT_CONFIG.weight_mode,
        "weight_mode_desc": "动态权重" if DEFAULT_CONFIG.weight_mode == "dynamic" else "固定权重",
        "ema_alpha": DEFAULT_CONFIG.ema_alpha,
        "confidence": final_corr,
        "confidence_threshold": DEFAULT_CONFIG.correlation_threshold,
        "weight_info": weight_info,
        "stability_thresholds": DEFAULT_CONFIG.stability_thresholds,
        "configs": [],
        "example": None,
        "latest_prices": latest_prices,
    }
    for cfg in ALL_CONFIGS:
        res = results.get(cfg.name)
        metrics = res.metrics if res else None
        payload["configs"].append(
            {
                "name": cfg.name,
                "emoji": cfg.emoji,
                "window_hours": cfg.window_hours,
                "refresh_interval": cfg.refresh_interval,
                "beta": metrics.beta if metrics else None,
                "correlation": metrics.correlation if metrics else None,
                "cov": metrics.cov if metrics else None,
                "var_eth": metrics.var_eth if metrics else None,
                "std_btc": metrics.std_btc if metrics else None,
                "std_eth": metrics.std_eth if metrics else None,
                "alpha": metrics.alpha if metrics else None,
                "eps_std": metrics.residual_std if metrics else None,
                "beta_volatility": (
                    (res.beta_std / abs(metrics.beta))
                    if res and res.beta_std is not None and metrics and metrics.beta
                    else None
                ),
                "beta_stable": res.beta_stable if res else None,
                "updated_at": res.updated_at if res else None,
                "data_points": metrics.data_points if metrics else 0,
                "error": res.error if res else None,
            }
        )
    if beta_final is not None:
        example_long = DEFAULT_CONFIG.example_notional
        payload["example"] = {
            "btc_long": example_long,
            "eth_short": example_long * beta_final,
        }
    return payload
