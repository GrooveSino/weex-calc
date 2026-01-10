#!/usr/bin/env python3
"""Beta监控器配置"""

from datetime import timezone, timedelta

# 东八区时区
TIMEZONE_CST = timezone(timedelta(hours=8))

# 数据库配置
DEFAULT_DB_PATH = "data/weex.db"

# 最小数据要求
MIN_DATA_MINUTES = 15  # 至少需要15分钟数据

# 数据对齐参数
MAX_FILL_GAP = 5  # 前向填充最大时间差（秒）- 超过此值的历史数据被认为过时
RESAMPLE_INTERVAL = 10  # 重采样间隔（秒）

# Beta阈值
CORRELATION_THRESHOLD = 0.6  # 相关性阈值
BETA_STABILITY_THRESHOLD = 0.2  # beta波动阈值（20%）


# 三种配置模式
class BetaConfig:
    """Beta计算配置"""

    def __init__(
        self, name: str, window_hours: float, refresh_interval: int, emoji: str
    ):
        self.name = name
        self.window_hours = window_hours
        self.refresh_interval = refresh_interval
        self.emoji = emoji


# 预定义配置
CONSERVATIVE_CONFIG = BetaConfig("保守", 2.0, 30, "🐢")
BALANCED_CONFIG = BetaConfig("平衡", 1.0, 10, "⚖️")
AGGRESSIVE_CONFIG = BetaConfig("激进", 0.5, 1, "🚀")

# 所有配置
ALL_CONFIGS = [CONSERVATIVE_CONFIG, BALANCED_CONFIG, AGGRESSIVE_CONFIG]
