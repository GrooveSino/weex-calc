#!/usr/bin/env python3
"""Beta监控器 - CLI入口

多周期Beta监控系统，同时显示三种配置：
- 🐢 保守：2小时窗口，30秒刷新（稳定，适合长期策略）
- ⚖️ 平衡：1小时窗口，10秒刷新（平衡，推荐使用）
- 🚀 激进：30分钟窗口，1秒刷新（敏感，适合高频交易）

按 Ctrl+C 退出。
"""
import asyncio
import sys
from pathlib import Path
import typer

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.beta_monitor import monitor_beta, DEFAULT_DB_PATH

app = typer.Typer(help="多周期Beta监控器")


@app.command()
def main(
    db_path: Path = typer.Option(
        DEFAULT_DB_PATH,
        "--db-path", "-d",
        help="SQLite 数据库文件路径"
    ),
):
    """
    多周期Beta监控器

    实时计算并显示三种不同配置的 BTC/ETH beta 值：

    🐢 保守配置：2小时窗口，30秒刷新 - 最稳定
    ⚖️ 平衡配置：1小时窗口，10秒刷新 - 推荐使用
    🚀 激进配置：30分钟窗口，1秒刷新 - 最敏感

    通过对比三个窗口的结果，可以更全面地判断市场状态。

    按 Ctrl+C 退出。
    """
    asyncio.run(monitor_beta(db_path))


if __name__ == "__main__":
    app()
