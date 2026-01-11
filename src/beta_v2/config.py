"""Beta v2 configuration."""

from dataclasses import dataclass
from typing import Optional

DEFAULT_BETA_V2_DB_PATH = "data/beta_v2.db"


@dataclass(frozen=True)
class BetaV2Config:
    # 可信度阈值：相关性低于该值时代表联动不可靠
    correlation_threshold: float = 0.65
    # 稳定性阈值：最近几次 beta 的相对波动率超过该值则判定不稳定
    stability_threshold: float = 0.2
    # 分窗口稳定性阈值（相对波动率）：覆盖时使用该值优先
    stability_thresholds: Optional[dict[str, float]] = None
    # 示例对冲名义本金（用于 UI 示例，不影响计算）
    example_notional: float = 10000.0
    # 权重模式：dynamic 表示按相关性+残差自适应；fixed 表示固定权重
    weight_mode: str = "dynamic"  # "dynamic" or "fixed"
    # 固定权重：key 为窗口小时数，value 为权重
    fixed_weights: Optional[dict[float, float]] = None
    # 动态权重相关性门槛：低于该值的相关性权重被削弱
    dynamic_corr_floor: float = 0.4
    # 动态权重残差下限：防止残差过小导致权重异常放大
    dynamic_eps_floor: float = 1e-6
    # 动态权重稳定性惩罚系数：不稳定时乘以该系数
    unstable_weight_factor: float = 0.5
    # EMA 平滑系数：越小越平滑，越大越敏捷
    ema_alpha: float = 0.2
    # 重采样间隔（秒）：用于对齐 BTC/ETH 时间序列
    resample_interval: int = 5

    def __post_init__(self) -> None:
        if self.fixed_weights is None:
            # 默认固定权重（保守/平衡/激进）
            object.__setattr__(self, "fixed_weights", {
                               2.0: 0.6, 1.0: 0.3, 0.5: 0.1})
        if self.stability_thresholds is None:
            object.__setattr__(
                self,
                "stability_thresholds",
                {"激进": 0.08, "平衡": 0.04, "保守": 0.02},
            )


DEFAULT_CONFIG = BetaV2Config()
