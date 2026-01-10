#!/usr/bin/env python3
"""Beta计算器"""

import sqlite3
import time
from pathlib import Path
import numpy as np

from .config import (
    MIN_DATA_MINUTES,
    MAX_FILL_GAP,
    RESAMPLE_INTERVAL,
    CORRELATION_THRESHOLD,
    BETA_STABILITY_THRESHOLD,
)


class BetaCalculator:
    """Beta 计算器"""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.history = []  # 保存最近几次的beta值

    def get_data(self, window_hours: float, end_ts: float | None = None):
        """从数据库获取指定时间窗口的数据"""
        if not self.db_path.exists():
            return None, None

        try:
            conn = sqlite3.connect(self.db_path, timeout=0.2)
            conn.execute("PRAGMA busy_timeout=200;")
            cursor = conn.cursor()
        except sqlite3.Error:
            return None, None

        # 计算时间窗口
        end_time = end_ts if end_ts is not None else time.time()
        start_time = end_time - (window_hours * 3600)

        # 获取 BTCUSDT 数据
        try:
            cursor.execute(
                """
                SELECT timestamp, price
                FROM ticks
                WHERE symbol = 'BTCUSDT' AND timestamp BETWEEN ? AND ?
                ORDER BY timestamp
            """,
                (start_time, end_time),
            )
            btc_data = cursor.fetchall()

            # 获取 ETHUSDT 数据
            cursor.execute(
                """
                SELECT timestamp, price
                FROM ticks
                WHERE symbol = 'ETHUSDT' AND timestamp BETWEEN ? AND ?
                ORDER BY timestamp
            """,
                (start_time, end_time),
            )
            eth_data = cursor.fetchall()
        except sqlite3.Error:
            return None, None
        finally:
            conn.close()

        if not btc_data or not eth_data:
            return None, None

        return btc_data, eth_data

    def align_data(self, btc_data, eth_data, interval: int | None = None):
        """对齐时间戳，使用固定间隔重采样 + 前向填充"""
        if not btc_data or not eth_data:
            return None, None

        # 确定时间范围
        all_timestamps = [ts for ts, _ in btc_data] + [ts for ts, _ in eth_data]
        start_time = min(all_timestamps)
        end_time = max(all_timestamps)

        # 使用配置的重采样间隔（平衡数据量和精度）
        interval = interval or RESAMPLE_INTERVAL
        time_points = np.arange(int(start_time), int(end_time) + 1, interval)

        if len(time_points) < 2:
            return None, None

        # 前向填充函数：对于每个时间点，找最近的历史价格（带时间窗口限制）
        def forward_fill(data, time_points, max_gap=MAX_FILL_GAP):
            """对于每个时间点，使用最近的历史价格，但不超过 max_gap 秒

            Args:
                data: [(timestamp, price), ...] 数据列表
                time_points: 采样时间点数组
                max_gap: 最大允许的时间差（秒），超过此值的历史数据被认为过时
            """
            prices = []
            data_sorted = sorted(data)  # 按时间排序
            data_idx = 0
            current_price = None
            current_time = None

            for tp in time_points:
                # 向前推进到 tp 之前的最后一个价格
                while data_idx < len(data_sorted) and data_sorted[data_idx][0] <= tp:
                    current_price = data_sorted[data_idx][1]
                    current_time = data_sorted[data_idx][0]
                    data_idx += 1

                # 检查时间差：只有在 max_gap 秒内的数据才有效
                if current_price is not None and current_time is not None:
                    time_diff = tp - current_time
                    if time_diff <= max_gap:
                        prices.append(current_price)
                    else:
                        # 数据过时，不使用
                        prices.append(None)
                else:
                    prices.append(None)

            return prices

        btc_prices = forward_fill(btc_data, time_points, max_gap=MAX_FILL_GAP)
        eth_prices = forward_fill(eth_data, time_points, max_gap=MAX_FILL_GAP)

        # 只保留两者都有价格的时间点
        aligned_btc = []
        aligned_eth = []
        for b, e in zip(btc_prices, eth_prices):
            if b is not None and e is not None:
                aligned_btc.append(b)
                aligned_eth.append(e)

        if len(aligned_btc) < 2:
            return None, None

        return np.array(aligned_btc), np.array(aligned_eth)

    def calculate_log_returns(self, prices):
        """计算对数收益率"""
        if len(prices) < 2:
            return None
        return np.log(prices[1:] / prices[:-1])

    def calculate_beta(self, window_hours: float, end_ts: float | None = None):
        """计算 beta 及相关统计量"""
        # 获取数据
        btc_data, eth_data = self.get_data(window_hours, end_ts=end_ts)

        if btc_data is None or eth_data is None:
            return {"beta": None, "error": "数据库中没有数据", "data_points": 0}

        # 对齐数据
        btc_prices, eth_prices = self.align_data(btc_data, eth_data)

        if btc_prices is None or eth_prices is None:
            return {"beta": None, "error": "无法对齐数据", "data_points": 0}

        data_points = len(btc_prices)

        # 检查数据点数量
        min_points = int((MIN_DATA_MINUTES / 60) * (3600 / 60))  # 假设每分钟约1个数据点
        if data_points < min_points:
            return {
                "beta": None,
                "error": f"数据不足（需要至少{MIN_DATA_MINUTES}分钟数据）",
                "data_points": data_points,
                "min_points": min_points,
            }

        # 计算对数收益率
        r_btc = self.calculate_log_returns(btc_prices)
        r_eth = self.calculate_log_returns(eth_prices)

        if r_btc is None or r_eth is None:
            return {"beta": None, "error": "无法计算收益率", "data_points": data_points}

        # 计算统计量
        cov_matrix = np.cov(r_btc, r_eth)
        cov = cov_matrix[0, 1]  # BTC-ETH 协方差
        var_eth = np.var(r_eth)  # ETH 方差
        std_btc = np.std(r_btc)
        std_eth = np.std(r_eth)

        # 检查方差是否太小
        if var_eth < 1e-10:
            return {
                "beta": None,
                "error": "ETH波动太小，beta不可靠",
                "data_points": data_points,
                "var_eth": var_eth,
            }

        # 计算 beta
        beta = cov / var_eth

        # 计算相关性
        correlation = cov / (std_btc * std_eth) if (std_btc * std_eth) > 0 else 0

        # 稳定性检查
        self.history.append(beta)
        if len(self.history) > 10:
            self.history.pop(0)

        beta_stable = True
        beta_std = 0
        if len(self.history) >= 3:
            beta_std = np.std(self.history[-3:])
            avg_beta = np.mean(self.history[-3:])
            if avg_beta != 0:
                beta_volatility = beta_std / abs(avg_beta)
                beta_stable = beta_volatility < BETA_STABILITY_THRESHOLD

        # 综合判断
        beta_ok = (
            correlation >= CORRELATION_THRESHOLD and beta_stable and var_eth >= 1e-10
        )

        return {
            "beta": beta,
            "correlation": correlation,
            "var_eth": var_eth,
            "std_btc": std_btc,
            "std_eth": std_eth,
            "beta_std": beta_std,
            "beta_stable": beta_stable,
            "beta_ok": beta_ok,
            "data_points": data_points,
            "time_span_hours": window_hours,
            "btc_latest": btc_prices[-1],
            "eth_latest": eth_prices[-1],
        }
