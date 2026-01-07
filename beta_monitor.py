#!/usr/bin/env python3
"""Beta 监控器 - 实时计算并显示 BTC/ETH 的 beta 值及解读"""
import asyncio
import sqlite3
import time
import numpy as np
from datetime import datetime, timedelta, timezone
from pathlib import Path

import typer
from rich.console import Console
from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

# 东八区
TIMEZONE_CST = timezone(timedelta(hours=8))

# 配置
DEFAULT_DB_PATH = "data/weex_ticks.db"
DEFAULT_WINDOW_HOURS = 2.0  # 滚动窗口：2小时
MIN_DATA_MINUTES = 15  # 至少需要15分钟数据
REFRESH_INTERVAL = 10  # 每10秒更新一次
CORRELATION_THRESHOLD = 0.6  # 相关性阈值
BETA_STABILITY_THRESHOLD = 0.2  # beta波动阈值（20%）
MAX_FILL_GAP = 5  # 前向填充最大时间差（秒）- 超过此值的历史数据被认为过时
RESAMPLE_INTERVAL = 10  # 重采样间隔（秒）

app = typer.Typer(help="Beta 监控器")
console = Console()


class BetaCalculator:
    """Beta 计算器"""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.history = []  # 保存最近几次的beta值

    def get_data(self, window_hours: float):
        """从数据库获取指定时间窗口的数据"""
        if not self.db_path.exists():
            return None, None

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # 计算时间窗口
        now = time.time()
        start_time = now - (window_hours * 3600)

        # 获取 BTCUSDT 数据
        cursor.execute("""
            SELECT timestamp, price
            FROM ticks
            WHERE symbol = 'BTCUSDT' AND timestamp >= ?
            ORDER BY timestamp
        """, (start_time,))
        btc_data = cursor.fetchall()

        # 获取 ETHUSDT 数据
        cursor.execute("""
            SELECT timestamp, price
            FROM ticks
            WHERE symbol = 'ETHUSDT' AND timestamp >= ?
            ORDER BY timestamp
        """, (start_time,))
        eth_data = cursor.fetchall()

        conn.close()

        if not btc_data or not eth_data:
            return None, None

        return btc_data, eth_data

    def align_data(self, btc_data, eth_data):
        """对齐时间戳，使用固定间隔重采样 + 前向填充"""
        if not btc_data or not eth_data:
            return None, None

        # 确定时间范围
        all_timestamps = [ts for ts, _ in btc_data] + [ts for ts, _ in eth_data]
        start_time = min(all_timestamps)
        end_time = max(all_timestamps)

        # 使用配置的重采样间隔（平衡数据量和精度）
        interval = RESAMPLE_INTERVAL
        time_points = np.arange(int(start_time), int(end_time) + 1, interval)

        if len(time_points) < 2:
            return None, None

        # 前向填充函数：对于每个时间点，找最近的历史价格（带时间窗口限制）
        def forward_fill(data, time_points, max_gap=5):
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

    def calculate_beta(self, window_hours: float):
        """计算 beta 及相关统计量"""
        # 获取数据
        btc_data, eth_data = self.get_data(window_hours)

        if btc_data is None or eth_data is None:
            return {
                'beta': None,
                'error': '数据库中没有数据',
                'data_points': 0
            }

        # 对齐数据
        btc_prices, eth_prices = self.align_data(btc_data, eth_data)

        if btc_prices is None or eth_prices is None:
            return {
                'beta': None,
                'error': '无法对齐数据',
                'data_points': 0
            }

        data_points = len(btc_prices)

        # 检查数据点数量
        min_points = int((MIN_DATA_MINUTES / 60) * (3600 / 60))  # 假设每分钟约1个数据点
        if data_points < min_points:
            return {
                'beta': None,
                'error': f'数据不足（需要至少{MIN_DATA_MINUTES}分钟数据）',
                'data_points': data_points,
                'min_points': min_points
            }

        # 计算对数收益率
        r_btc = self.calculate_log_returns(btc_prices)
        r_eth = self.calculate_log_returns(eth_prices)

        if r_btc is None or r_eth is None:
            return {
                'beta': None,
                'error': '无法计算收益率',
                'data_points': data_points
            }

        # 计算统计量
        cov_matrix = np.cov(r_btc, r_eth)
        cov = cov_matrix[0, 1]  # BTC-ETH 协方差
        var_eth = np.var(r_eth)  # ETH 方差
        std_btc = np.std(r_btc)
        std_eth = np.std(r_eth)

        # 检查方差是否太小
        if var_eth < 1e-10:
            return {
                'beta': None,
                'error': 'ETH波动太小，beta不可靠',
                'data_points': data_points,
                'var_eth': var_eth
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
            correlation >= CORRELATION_THRESHOLD and
            beta_stable and
            var_eth >= 1e-10
        )

        return {
            'beta': beta,
            'correlation': correlation,
            'var_eth': var_eth,
            'std_btc': std_btc,
            'std_eth': std_eth,
            'beta_std': beta_std,
            'beta_stable': beta_stable,
            'beta_ok': beta_ok,
            'data_points': data_points,
            'time_span_hours': window_hours,
            'btc_latest': btc_prices[-1],
            'eth_latest': eth_prices[-1]
        }


class BetaDisplay:
    """Beta 显示界面"""

    def __init__(self, calculator: BetaCalculator, window_hours: float, refresh_interval: int):
        self.calculator = calculator
        self.window_hours = window_hours
        self.refresh_interval = refresh_interval
        self.last_update = None
        self.update_count = 0
        self.next_update_time = None

    def generate_header(self) -> Panel:
        """生成头部信息"""
        now = datetime.now(tz=TIMEZONE_CST)

        info_text = Text()
        info_text.append("📊 Beta 监控器\n\n", style="bold cyan")

        # 第一行：时间和更新信息
        info_text.append(f"当前时间: ", style="dim")
        info_text.append(f"{now.strftime('%Y-%m-%d %H:%M:%S')}  ", style="yellow")
        info_text.append(f"更新次数: ", style="dim")
        info_text.append(f"{self.update_count}\n", style="cyan")

        # 第二行：倒计时
        if self.next_update_time:
            remaining = max(0, int(self.next_update_time - time.time()))
            info_text.append(f"⏱️  下次更新: ", style="dim")
            if remaining > 0:
                info_text.append(f"{remaining} 秒\n", style="green bold")
            else:
                info_text.append(f"计算中...\n", style="yellow bold")
        else:
            info_text.append(f"⏱️  下次更新: ", style="dim")
            info_text.append(f"初始化中...\n", style="yellow")

        # 第三行：算法参数
        info_text.append(f"\n⚙️  算法参数:\n", style="bold magenta")
        info_text.append(f"  滚动窗口: ", style="dim")
        info_text.append(f"{self.window_hours}h  ", style="cyan")
        info_text.append(f"刷新间隔: ", style="dim")
        info_text.append(f"{self.refresh_interval}s  ", style="cyan")
        info_text.append(f"重采样: ", style="dim")
        info_text.append(f"{RESAMPLE_INTERVAL}s\n", style="cyan")

        info_text.append(f"  时间容差: ", style="dim")
        info_text.append(f"{MAX_FILL_GAP}s  ", style="cyan")
        info_text.append(f"相关性阈值: ", style="dim")
        info_text.append(f"{CORRELATION_THRESHOLD}  ", style="cyan")
        info_text.append(f"Beta稳定性: ", style="dim")
        info_text.append(f"{BETA_STABILITY_THRESHOLD*100:.0f}%\n", style="cyan")

        # 第四行：数据库
        info_text.append(f"\n💾 数据库: ", style="dim")
        info_text.append(f"{self.calculator.db_path}", style="green")

        return Panel(info_text, title="[bold]系统信息[/bold]", border_style="blue")

    def interpret_beta(self, beta: float) -> str:
        """解读 beta 值"""
        if beta is None:
            return "无法计算"

        if abs(beta - 1.0) < 0.05:
            return "BTC与ETH几乎完全同步"
        elif beta > 1.2:
            return "BTC波动明显大于ETH（高敏感）"
        elif beta > 1.05:
            return "BTC波动略大于ETH"
        elif beta > 0.95:
            return "BTC与ETH波动接近"
        elif beta > 0.8:
            return "BTC波动略小于ETH"
        else:
            return "BTC波动明显小于ETH（低敏感）"

    def hedge_ratio_example(self, beta: float) -> str:
        """对冲比例示例"""
        if beta is None:
            return "N/A"

        # ETH 为盈利腿的例子
        eth_long = 1_000_000
        btc_short = eth_long / beta

        return f"做多 ETH $1,000,000 → 做空 BTC ${btc_short:,.0f}"

    def generate_beta_panel(self, result: dict) -> Panel:
        """生成 beta 信息面板"""
        text = Text()
        text.append("🎯 Beta 计算结果\n\n", style="bold yellow")

        if result['beta'] is None:
            # 错误情况
            text.append("❌ ", style="red bold")
            text.append(f"{result.get('error', '未知错误')}\n\n", style="red")
            text.append(f"数据点数: ", style="dim")
            text.append(f"{result.get('data_points', 0)}\n", style="yellow")
            if 'min_points' in result:
                text.append(f"需要数据点: ", style="dim")
                text.append(f"{result['min_points']}\n", style="yellow")
        else:
            # 成功计算
            beta = result['beta']
            text.append(f"β 值: ", style="dim")
            text.append(f"{beta:.4f}\n", style="cyan bold")

            text.append(f"解读: ", style="dim")
            text.append(f"{self.interpret_beta(beta)}\n\n", style="green")

            # 统计信息
            text.append(f"相关性: ", style="dim")
            corr_color = "green" if result['correlation'] >= CORRELATION_THRESHOLD else "red"
            text.append(f"{result['correlation']:.4f}", style=f"{corr_color} bold")
            text.append(f" (阈值: {CORRELATION_THRESHOLD})\n", style="dim")

            text.append(f"ETH波动率: ", style="dim")
            text.append(f"{result['std_eth']*100:.3f}%\n", style="cyan")

            text.append(f"BTC波动率: ", style="dim")
            text.append(f"{result['std_btc']*100:.3f}%\n", style="cyan")

            if len(self.calculator.history) >= 3:
                text.append(f"Beta稳定性: ", style="dim")
                stable_color = "green" if result['beta_stable'] else "red"
                text.append(f"{'✓ 稳定' if result['beta_stable'] else '✗ 不稳定'}", style=f"{stable_color} bold")
                text.append(f" (标准差: {result['beta_std']:.4f})\n", style="dim")

            text.append(f"\n综合判断: ", style="dim")
            ok_color = "green" if result['beta_ok'] else "red"
            text.append(f"{'✓ 可以交易' if result['beta_ok'] else '✗ 不建议交易'}\n\n", style=f"{ok_color} bold")

            # 数据信息
            text.append(f"数据点数: ", style="dim")
            text.append(f"{result['data_points']}\n", style="yellow")

            text.append(f"时间窗口: ", style="dim")
            text.append(f"{result['time_span_hours']:.1f} 小时\n", style="yellow")

        return Panel(text, title="[bold]Beta 分析[/bold]", border_style="green")

    def generate_hedge_panel(self, result: dict) -> Panel:
        """生成对冲示例面板"""
        text = Text()
        text.append("💰 对冲配置示例\n\n", style="bold magenta")

        if result['beta'] is None:
            text.append("Beta 无效，无法生成示例", style="dim")
        else:
            beta = result['beta']

            text.append("【场景1】ETH 为盈利腿:\n", style="cyan bold")
            text.append(f"  做多 ETH: $1,000,000\n", style="green")
            text.append(f"  做空 BTC: ${1_000_000/beta:,.0f}\n", style="red")
            text.append(f"  比例: 1 : {1/beta:.4f}\n\n", style="dim")

            text.append("【场景2】BTC 为盈利腿:\n", style="cyan bold")
            text.append(f"  做多 BTC: $1,000,000\n", style="green")
            text.append(f"  做空 ETH: ${1_000_000*beta:,.0f}\n", style="red")
            text.append(f"  比例: 1 : {beta:.4f}\n\n", style="dim")

            text.append("含义说明:\n", style="yellow bold")
            if beta > 1:
                text.append(f"  ETH涨1% → BTC预期涨{beta:.2f}%\n", style="dim")
            else:
                text.append(f"  ETH涨1% → BTC预期涨{beta:.2f}%\n", style="dim")

            # 当前价格
            text.append(f"\n当前价格:\n", style="yellow bold")
            text.append(f"  BTC: ${result['btc_latest']:,.2f}\n", style="cyan")
            text.append(f"  ETH: ${result['eth_latest']:,.2f}\n", style="cyan")

        return Panel(text, title="[bold]对冲配置[/bold]", border_style="magenta")

    def generate_layout(self, result: dict) -> Layout:
        """生成完整布局"""
        layout = Layout()
        layout.split_column(
            Layout(name="header", size=12),
            Layout(name="body"),
        )

        layout["header"].update(self.generate_header())

        # 根据结果决定body布局
        if result['beta'] is not None:
            body_layout = Layout()
            body_layout.split_row(
                Layout(self.generate_beta_panel(result)),
                Layout(self.generate_hedge_panel(result))
            )
            layout["body"].update(body_layout)
        else:
            layout["body"].update(self.generate_beta_panel(result))

        return layout


async def monitor_beta(
    db_path: Path,
    window_hours: float,
    refresh_interval: int
):
    """监控 beta"""
    calculator = BetaCalculator(db_path)
    display = BetaDisplay(calculator, window_hours, refresh_interval)

    # 获取实时价格的辅助函数
    def get_latest_prices():
        """从数据库获取最新价格"""
        if not db_path.exists():
            return None, None

        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        cursor.execute("SELECT price FROM ticks WHERE symbol = 'BTCUSDT' ORDER BY timestamp DESC LIMIT 1")
        btc_row = cursor.fetchone()
        btc_price = btc_row[0] if btc_row else None

        cursor.execute("SELECT price FROM ticks WHERE symbol = 'ETHUSDT' ORDER BY timestamp DESC LIMIT 1")
        eth_row = cursor.fetchone()
        eth_price = eth_row[0] if eth_row else None

        conn.close()
        return btc_price, eth_price

    with Live(display.generate_layout({'beta': None, 'error': '正在初始化...', 'data_points': 0}),
              console=console, refresh_per_second=1, screen=True) as live:
        try:
            while True:
                # 设置下次更新时间
                display.next_update_time = time.time() + refresh_interval

                # 计算 beta
                result = calculator.calculate_beta(window_hours)

                # 更新计数
                display.update_count += 1
                display.last_update = datetime.now(tz=TIMEZONE_CST)

                # 更新显示
                live.update(display.generate_layout(result))

                # 等待下次更新（期间每秒更新一次显示以刷新倒计时和实时价格）
                for _ in range(refresh_interval):
                    await asyncio.sleep(1)

                    # 获取实时价格并更新到 result 中
                    btc_price, eth_price = get_latest_prices()
                    if btc_price and eth_price and result['beta'] is not None:
                        result['btc_latest'] = btc_price
                        result['eth_latest'] = eth_price

                    # 刷新显示（主要是倒计时和价格）
                    live.update(display.generate_layout(result))

        except KeyboardInterrupt:
            console.print("\n[yellow]监控已停止[/yellow]")


@app.command()
def main(
    db_path: Path = typer.Option(
        DEFAULT_DB_PATH,
        "--db-path", "-d",
        help="SQLite 数据库文件路径"
    ),
    window_hours: float = typer.Option(
        DEFAULT_WINDOW_HOURS,
        "--window", "-w",
        help="滚动窗口（小时）"
    ),
    refresh_interval: int = typer.Option(
        REFRESH_INTERVAL,
        "--interval", "-i",
        help="刷新间隔（秒）"
    ),
):
    """
    Beta 监控器

    实时计算并显示 BTC/ETH 的 beta 值，用于中性对冲策略。

    按 Ctrl+C 退出。
    """
    asyncio.run(monitor_beta(db_path, window_hours, refresh_interval))


if __name__ == "__main__":
    app()
