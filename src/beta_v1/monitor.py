#!/usr/bin/env python3
"""Beta监控主逻辑"""

import asyncio
import sqlite3
import time
from pathlib import Path
from datetime import datetime

from rich.console import Console
from rich.live import Live

from .calculator import BetaCalculator
from .display import MultiWindowDisplay
from .config import TIMEZONE_CST, ALL_CONFIGS
from .storage import ensure_results_table, insert_beta_result, prune_if_oversize

console = Console()


async def monitor_beta(db_path: Path):
    """多窗口Beta监控"""

    # 为每个配置创建独立的计算器
    calculators = {}
    for config in ALL_CONFIGS:
        calculators[config.name] = BetaCalculator(db_path)

    # 创建显示
    display = MultiWindowDisplay(calculators, db_path)

    # 初始化结果表
    conn = sqlite3.connect(db_path)
    ensure_results_table(conn)
    conn.close()

    # 获取实时价格的辅助函数
    def get_latest_prices():
        """从数据库获取最新价格"""
        if not db_path.exists():
            return None, None

        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        cursor.execute(
            "SELECT price FROM ticks WHERE symbol = 'BTCUSDT' ORDER BY timestamp DESC LIMIT 1"
        )
        btc_row = cursor.fetchone()
        btc_price = btc_row[0] if btc_row else None

        cursor.execute(
            "SELECT price FROM ticks WHERE symbol = 'ETHUSDT' ORDER BY timestamp DESC LIMIT 1"
        )
        eth_row = cursor.fetchone()
        eth_price = eth_row[0] if eth_row else None

        conn.close()
        return btc_price, eth_price

    # 每个窗口的上次更新时间
    last_update_times = {config.name: 0 for config in ALL_CONFIGS}

    # 初始化显示
    for config in ALL_CONFIGS:
        display.results[config.name] = {
            "beta": None,
            "error": "正在初始化...",
            "data_points": 0,
        }

    with Live(
        display.generate_layout(), console=console, refresh_per_second=2, screen=True
    ) as live:
        try:
            while True:
                current_time = time.time()

                # 检查每个窗口是否需要更新
                for config in ALL_CONFIGS:
                    time_since_last = current_time - last_update_times[config.name]

                    if time_since_last >= config.refresh_interval:
                        # 设置下次更新时间
                        display.next_update_times[config.name] = (
                            current_time + config.refresh_interval
                        )

                        # 计算beta
                        result = calculators[config.name].calculate_beta(
                            config.window_hours
                        )
                        result["updated_at"] = current_time
                        result["updated_at_iso"] = datetime.fromtimestamp(
                            current_time, tz=TIMEZONE_CST
                        ).isoformat(timespec="seconds")

                        # 更新计数
                        display.update_counts[config.name] += 1
                        display.set_session_written(display.session_written + 1)

                        # 保存结果
                        display.results[config.name] = result

                        # 写入数据库
                        conn = sqlite3.connect(db_path)
                        ensure_results_table(conn)
                        insert_beta_result(
                            conn,
                            {
                                "ts": current_time,
                                "window_name": config.name,
                                "window_hours": config.window_hours,
                                "beta": result.get("beta"),
                                "correlation": result.get("correlation"),
                                "beta_ok": result.get("beta_ok"),
                                "beta_stable": result.get("beta_stable"),
                                "data_points": result.get("data_points"),
                                "error": result.get("error"),
                                "updated_at": result.get("updated_at"),
                                "updated_at_iso": result.get("updated_at_iso"),
                            },
                        )
                        conn.commit()
                        conn.close()

                        # 清理：超过 1GB 就逐步删除最旧记录
                        prune_if_oversize(db_path, max_bytes=1_000_000_000)

                        # 记录更新时间
                        last_update_times[config.name] = current_time

                # 实时更新价格（每秒）
                btc_price, eth_price = get_latest_prices()
                if btc_price and eth_price:
                    for config in ALL_CONFIGS:
                        result = display.results.get(config.name)
                        if result and result.get("beta") is not None:
                            result["btc_latest"] = btc_price
                            result["eth_latest"] = eth_price

                # 刷新显示
                live.update(display.generate_layout())

                # 等待1秒（激进窗口的刷新间隔）
                await asyncio.sleep(1)

        except KeyboardInterrupt:
            console.print("\n[yellow]监控已停止[/yellow]")
