"""TUI layout for beta v2."""

from datetime import datetime
from pathlib import Path

from rich.console import Console
from rich.layout import Layout
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from beta_v1.config import ALL_CONFIGS, TIMEZONE_CST
from ..config import DEFAULT_CONFIG
from ..core.models import WindowResult

console = Console()


def build_layout(
    results: dict[str, WindowResult],
    beta_final: float | None,
    weight_info: str,
    ticks_db_path: Path,
    beta_db_path: Path,
    web_url: str,
    session_written: int | None = None,
    total_rows: int | None = None,
    latest_prices: dict | None = None,
    error_message: str | None = None,
    write_error: str | None = None,
    memory_info: dict | None = None,
) -> Layout:
    layout = Layout()
    layout.split_column(
        Layout(name="header"),
        Layout(name="body", ratio=1),
        Layout(name="footer", size=20),
    )

    now = datetime.now(tz=TIMEZONE_CST).strftime("%Y-%m-%d %H:%M:%S")
    header = Text()
    header.append("📊 Beta v2 (OLS + 分层融合)\n", style="bold cyan")
    header.append(f"时间: {now}\n", style="yellow")
    header.append(f"Ticks DB: {ticks_db_path}\n", style="green")
    header.append(f"Beta DB: {beta_db_path}\n", style="green")
    header.append(f"Web: {web_url}\n", style="cyan")
    session_text = f"{session_written:,}" if session_written is not None else "--"
    total_text = f"{total_rows:,}" if total_rows is not None else "--"
    header.append(f"本次写入: {session_text}  总记录: {total_text}\n", style="magenta")
    if memory_info:
        rss_mb = memory_info.get("rss_mb")
        vms_mb = memory_info.get("vms_mb")
        rss_peak_mb = memory_info.get("rss_peak_mb")
        rss_text = f"{rss_mb:.2f} MB" if isinstance(rss_mb, (int, float)) else "--"
        vms_text = f"{vms_mb:.2f} MB" if isinstance(vms_mb, (int, float)) else "--"
        peak_text = (
            f"{rss_peak_mb:.2f} MB"
            if isinstance(rss_peak_mb, (int, float))
            else "--"
        )
        header.append(
            f"内存: RSS {rss_text} | VMS {vms_text} | RSS峰值 {peak_text}\n",
            style="bright_blue",
        )
    if write_error:
        header.append(f"写入异常: {write_error}\n", style="bold red")
    if latest_prices:
        btc = latest_prices.get("btc") or {}
        eth = latest_prices.get("eth") or {}
        btc_price = btc.get("price")
        btc_ts = btc.get("ts")
        eth_price = eth.get("price")
        eth_ts = eth.get("ts")
        btc_time = (
            datetime.fromtimestamp(btc_ts, tz=TIMEZONE_CST).strftime("%H:%M:%S")
            if btc_ts
            else "--"
        )
        eth_time = (
            datetime.fromtimestamp(eth_ts, tz=TIMEZONE_CST).strftime("%H:%M:%S")
            if eth_ts
            else "--"
        )
        header.append(
            f"行情: BTC {btc_price if btc_price is not None else '--'} @ {btc_time} | "
            f"ETH {eth_price if eth_price is not None else '--'} @ {eth_time}\n",
            style="bold green",
        )
    header.append("公式: beta = Cov(r_btc, r_eth) / Var(r_eth)", style="dim")
    if error_message:
        header.append(f"\n异常: {error_message}", style="bold red")
    layout["header"].update(Panel(header, border_style="blue"))

    table = Table(title="窗口 Beta 明细", show_header=True, header_style="bold magenta")
    table.add_column("配置", style="bold white")
    table.add_column("Beta", justify="right")
    table.add_column("Corr", justify="right")
    table.add_column("Cov", justify="right")
    table.add_column("Var_eth", justify="right")
    table.add_column("Std_btc", justify="right")
    table.add_column("Std_eth", justify="right")
    table.add_column("点数", justify="right")
    table.add_column("错误", justify="right")

    for cfg in ALL_CONFIGS:
        res = results.get(cfg.name)
        metrics = res.metrics if res else None
        table.add_row(
            f"{cfg.emoji} {cfg.name} {cfg.window_hours}h",
            "" if not metrics else f"{metrics.beta:.6f}",
            "" if not metrics else f"{metrics.correlation:.6f}",
            "" if not metrics else f"{metrics.cov:.6e}",
            "" if not metrics else f"{metrics.var_eth:.6e}",
            "" if not metrics else f"{metrics.std_btc:.6e}",
            "" if not metrics else f"{metrics.std_eth:.6e}",
            str(metrics.data_points if metrics else 0),
            res.error if res else "",
        )

    layout["body"].update(Panel(table, border_style="green"))

    footer = Text()
    footer.append("OLS 公式 (含当前值):\n", style="bold yellow")
    for cfg in ALL_CONFIGS:
        res = results.get(cfg.name)
        metrics = res.metrics if res else None
        label = f"{cfg.window_hours}h"
        if not metrics:
            footer.append(f"{label}: β = Cov/Var = N/A\n", style="dim")
            continue
        footer.append(
            f"{label}: β = Cov(r_btc,r_eth)({metrics.cov:.6e}) / Var(r_eth)({metrics.var_eth:.6e}) = {metrics.beta:.6f}\n",
            style="cyan",
        )
        footer.append(
            f"{label}: r_btc = α({metrics.alpha:.6e}) + β({metrics.beta:.6f}) * r_eth + ε(σ={metrics.residual_std:.6e})\n",
            style="dim",
        )
    footer.append("\n融合公式 (频率分层):\n", style="bold yellow")
    footer.append(weight_info + "\n\n", style="cyan")
    footer.append("beta_final = ", style="dim")
    if beta_final is None:
        footer.append("N/A\n", style="red")
    else:
        footer.append(f"{beta_final:.6f}\n", style="bold green")
        example_long = DEFAULT_CONFIG.example_notional
        hedge_short = example_long * beta_final
        footer.append(
            f"示例: BTC 多 {example_long:.0f} USDT → ETH 空 {hedge_short:.0f} USDT\n",
            style="bold magenta",
        )
    layout["footer"].update(Panel(footer, border_style="magenta"))

    return layout
