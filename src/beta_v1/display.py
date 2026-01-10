#!/usr/bin/env python3
"""Beta显示界面"""

import time
import sqlite3
from datetime import datetime, timedelta
from rich.layout import Layout
from rich.panel import Panel
from rich.text import Text

from .config import (
    TIMEZONE_CST,
    CORRELATION_THRESHOLD,
    BETA_STABILITY_THRESHOLD,
    RESAMPLE_INTERVAL,
    MAX_FILL_GAP,
    ALL_CONFIGS,
)


class MultiWindowDisplay:
    """多窗口Beta显示界面"""

    def __init__(self, calculators: dict, db_path):
        """
        Args:
            calculators: {config_name: BetaCalculator} 字典
            db_path: 数据库路径
        """
        self.calculators = calculators
        self.db_path = db_path
        self.results = {}  # 存储每个窗口的最新结果
        self.update_counts = {name: 0 for name in calculators.keys()}
        self.next_update_times = {name: None for name in calculators.keys()}
        self.start_time = time.time()
        self.session_written = 0

    def set_session_written(self, count: int) -> None:
        self.session_written = count

    def get_total_rows(self) -> int:
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.execute("SELECT COUNT(*) FROM beta_results")
            total = cursor.fetchone()[0]
            conn.close()
            return total
        except Exception:
            return 0

    def generate_header(self) -> Panel:
        """生成头部信息"""
        now = datetime.now(tz=TIMEZONE_CST)
        uptime = timedelta(seconds=int(time.time() - self.start_time))
        days = uptime.days
        hours, remainder = divmod(uptime.seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        uptime_str = f"{days}d:{hours:02d}h:{minutes:02d}m:{seconds:02d}s"
        total_rows = self.get_total_rows()

        info_text = Text()
        info_text.append("📊 多周期Beta监控器\n\n", style="bold cyan")

        # 第一行：时间和数据库
        info_text.append("当前时间: ", style="dim")
        info_text.append(f"{now.strftime('%Y-%m-%d %H:%M:%S')}\n", style="yellow")
        info_text.append("💾 数据库: ", style="dim")
        info_text.append(f"{self.db_path}\n\n", style="green")

        info_text.append("⏱️ 运行时长: ", style="dim")
        info_text.append(f"{uptime_str}  ", style="cyan")
        info_text.append("📥 本次写入: ", style="dim")
        info_text.append(f"{self.session_written}  ", style="green")
        info_text.append("🧾 总记录: ", style="dim")
        info_text.append(f"{total_rows}\n\n", style="magenta")

        # 算法参数
        info_text.append("⚙️  算法参数: ", style="bold magenta")
        info_text.append(f"重采样={RESAMPLE_INTERVAL}s  ", style="cyan")
        info_text.append(f"时间容差={MAX_FILL_GAP}s  ", style="cyan")
        info_text.append(f"相关性阈值={CORRELATION_THRESHOLD}  ", style="cyan")
        info_text.append(
            f"Beta稳定性={BETA_STABILITY_THRESHOLD * 100:.0f}%", style="cyan"
        )

        return Panel(info_text, title="[bold]系统信息[/bold]", border_style="blue")

    def generate_window_panel(self, config, result) -> Panel:
        """生成单个窗口的面板"""
        text = Text()

        # 更新信息
        update_count = self.update_counts.get(config.name, 0)
        next_update = self.next_update_times.get(config.name)

        text.append("更新: ", style="dim")
        text.append(f"{update_count}次  ", style="cyan")

        if next_update:
            remaining = max(0, int(next_update - time.time()))
            if remaining > 0:
                text.append(f"⏱️ {remaining}s\n\n", style="green")
            else:
                text.append("⏱️ 计算中...\n\n", style="yellow")
        else:
            text.append("⏱️ 初始化...\n\n", style="yellow")

        updated_at = result.get("updated_at") if result else None
        if updated_at:
            updated_str = datetime.fromtimestamp(updated_at, tz=TIMEZONE_CST).strftime(
                "%Y-%m-%d %H:%M:%S"
            )
            text.append(f"刷新: {updated_str}\n\n", style="dim")

        if result and result.get("beta") is None:
            # 错误情况
            text.append(f"❌ {result.get('error', '未知错误')}\n", style="red")
            text.append(f"数据点: {result.get('data_points', 0)}\n", style="dim")
        elif result:
            # 成功计算
            beta = result["beta"]

            # Beta值
            text.append("β = ", style="dim")
            text.append(f"{beta:.4f}\n\n", style="cyan bold")

            # 相关性
            text.append("相关性: ", style="dim")
            corr_color = (
                "green" if result["correlation"] >= CORRELATION_THRESHOLD else "red"
            )
            text.append(f"{result['correlation']:.3f}\n", style=f"{corr_color} bold")

            # 稳定性
            text.append("稳定性: ", style="dim")
            if len(self.calculators[config.name].history) >= 3:
                stable_color = "green" if result["beta_stable"] else "red"
                stable_text = "✓ 稳定" if result["beta_stable"] else "✗ 波动"
                text.append(f"{stable_text}", style=f"{stable_color} bold")
                beta_std = result.get("beta_std", 0)
                text.append(f"  σ={beta_std:.4f}\n", style="dim")
            else:
                text.append("等待数据\n", style="yellow")

            # 波动率
            text.append("波动率: ", style="dim")
            text.append(f"BTC {result['std_btc'] * 100:.7f}%  ", style="cyan")
            text.append(f"ETH {result['std_eth'] * 100:.7f}%\n\n", style="cyan")

            # 综合判断
            text.append("判断: ", style="dim")
            ok_color = "green" if result["beta_ok"] else "red"
            ok_text = "✅ 可交易" if result["beta_ok"] else "❌ 不建议"
            text.append(f"{ok_text}\n\n", style=f"{ok_color} bold")

            # 数据信息
            text.append(f"数据: {result['data_points']}点", style="dim")

        border_color = "green" if (result and result.get("beta_ok")) else "red"
        return Panel(
            text,
            title=f"[bold]{config.emoji} {config.name}[/bold]",
            border_style=border_color,
        )

    def generate_footer(self) -> Panel:
        """生成底部对冲配置（基于平衡窗口）"""
        text = Text()
        text.append("💰 对冲配置 ", style="bold magenta")
        text.append("(基于平衡窗口)\n\n", style="dim")

        # 使用平衡窗口的结果
        balanced_result = self.results.get("平衡")

        if balanced_result and balanced_result.get("beta") is not None:
            beta = balanced_result["beta"]
            btc_price = balanced_result.get("btc_latest", 0)
            eth_price = balanced_result.get("eth_latest", 0)

            # 当前价格
            text.append("当前价格:  ", style="yellow bold")
            text.append(f"BTC ${btc_price:,.2f}  ", style="cyan")
            text.append(f"ETH ${eth_price:,.2f}\n\n", style="cyan")

            # 场景1：ETH为盈利腿
            text.append("【场景1】ETH 为盈利腿:\n", style="cyan bold")
            text.append("  做多 ETH: $1,000,000\n", style="green")
            text.append(f"  做空 BTC: ${1_000_000 / beta:,.0f}\n", style="red")
            text.append(f"  比例: 1 : {1 / beta:.4f}\n\n", style="dim")

            # 场景2：BTC为盈利腿
            text.append("【场景2】BTC 为盈利腿:\n", style="cyan bold")
            text.append("  做多 BTC: $1,000,000\n", style="green")
            text.append(f"  做空 ETH: ${1_000_000 * beta:,.0f}\n", style="red")
            text.append(f"  比例: 1 : {beta:.4f}\n\n", style="dim")

            # Beta含义说明
            text.append("含义说明:\n", style="yellow bold")
            if beta > 1:
                text.append(f"  ETH涨1% → BTC预期涨{beta:.2f}%", style="dim")
            else:
                text.append(f"  ETH涨1% → BTC预期涨{beta:.2f}%", style="dim")
        else:
            text.append("等待平衡窗口数据...", style="dim")

        return Panel(text, title="[bold]对冲配置[/bold]", border_style="magenta")

    def generate_layout(self) -> Layout:
        """生成完整布局"""
        layout = Layout()
        layout.split_column(
            Layout(name="header", size=10, minimum_size=10),
            Layout(name="body", ratio=2, minimum_size=14),
            Layout(name="footer", ratio=1, minimum_size=16),
        )

        # 头部
        layout["header"].update(self.generate_header())

        # 主体：三栏布局
        body_layout = Layout()
        body_layout.split_row(*[Layout(name=config.name) for config in ALL_CONFIGS])

        # 更新每一栏
        for config in ALL_CONFIGS:
            result = self.results.get(config.name)
            body_layout[config.name].update(self.generate_window_panel(config, result))

        layout["body"].update(body_layout)

        # 底部
        layout["footer"].update(self.generate_footer())

        return layout
