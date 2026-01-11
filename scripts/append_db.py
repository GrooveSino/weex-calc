#!/usr/bin/env python3
"""实时抓取 weex 的 BTCUSDT 和 ETHUSDT 数据并存储到 SQLite."""

import asyncio
import importlib
import signal
import sqlite3
import time
import shutil
import sys
from collections import deque
from datetime import datetime, timedelta, timezone
from pathlib import Path

import typer
from rich.console import Console
from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

WeexSource = importlib.import_module("src.sources.weex").WeexSource


# 设置东八区时区
TIMEZONE_CST = timezone(timedelta(hours=8))


# 配置
WEEX_WS_URL = "wss://ws-spot.weex.com/v2/ws/public"
DEFAULT_SYMBOLS = ["BTCUSDT", "ETHUSDT"]
DEFAULT_DB_PATH = "data/weex.db"
DEFAULT_BATCH_SIZE = 1
DEFAULT_FLUSH_INTERVAL = 1.0
DEFAULT_CLEANUP_INTERVAL = 3600.0
DEFAULT_RETENTION_DAYS = 7
RECENT_TICKS_SIZE = 15  # 显示最近的 N 条数据
DEFAULT_BACKUP_DIR = Path("~/bak").expanduser()
DEFAULT_BACKUP_INTERVAL = 12 * 3600
DEFAULT_BACKUP_MAX_BYTES = 10 * 1024 * 1024 * 1024


app = typer.Typer(help="Weex 实时数据采集系统")
console = Console()


class TickDatabase:
    """管理 tick 数据的 SQLite 数据库."""

    def __init__(
        self, db_path: Path, batch_size: int, flush_interval: float, retention_days: int
    ):
        self.db_path = db_path
        self.batch_size = batch_size
        self.flush_interval = flush_interval
        self.retention_days = retention_days
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.db_path)
        self._conn.execute("PRAGMA journal_mode=WAL;")
        self._conn.execute("PRAGMA synchronous=NORMAL;")
        self._init_schema()
        self._pending: list[tuple] = []
        self._last_flush = time.monotonic()
        self._last_cleanup = time.monotonic()
        self.total_written = 0
        self.total_cleaned = 0
        self.total_duplicates = 0  # 统计重复数据
        self.pending_count = 0
        self._last_backup = time.monotonic()
        self.backup_dir = DEFAULT_BACKUP_DIR
        self.backup_interval = DEFAULT_BACKUP_INTERVAL
        self.backup_max_bytes = DEFAULT_BACKUP_MAX_BYTES

    def _init_schema(self):
        """初始化数据库表结构."""
        # 创建表
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS ticks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                price REAL NOT NULL,
                timestamp REAL NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(symbol, timestamp)
            )
            """
        )
        # 创建索引
        self._conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_ticks_symbol_ts ON ticks(symbol, timestamp);"
        )
        self._conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_ticks_timestamp ON ticks(timestamp);"
        )
        self._conn.commit()

    def add_tick(self, symbol: str, price: float, timestamp: float) -> dict | None:
        """添加一个 tick 到缓冲区."""
        self._pending.append((symbol, price, timestamp))
        self.pending_count = len(self._pending)

        # 检查是否需要刷新
        now = time.monotonic()
        flush_result = None
        if (
            len(self._pending) >= self.batch_size
            or (now - self._last_flush) >= self.flush_interval
        ):
            flush_result = self.flush()

        # 检查是否需要清理
        cleanup_result = None
        if (now - self._last_cleanup) >= DEFAULT_CLEANUP_INTERVAL:
            cleanup_result = self.cleanup_old_data()

        backup_result = None
        if (now - self._last_backup) >= self.backup_interval:
            backup_result = self.backup_db()
            self._last_backup = now

        if flush_result or cleanup_result or backup_result:
            return {
                "flush": flush_result,
                "cleanup": cleanup_result,
                "backup": backup_result,
            }
        return None

    def flush(self) -> dict | None:
        """将缓冲区的数据写入数据库."""
        if not self._pending:
            return None

        count = len(self._pending)

        # 使用 INSERT OR IGNORE 来忽略重复数据
        # 这样新旧脚本同时运行时不会产生重复记录
        created_at = datetime.now(tz=TIMEZONE_CST).isoformat(timespec="seconds")
        cursor = self._conn.executemany(
            """
            INSERT OR IGNORE INTO ticks (symbol, price, timestamp, created_at)
            VALUES (?, ?, ?, ?)
            """,
            [
                (symbol, price, timestamp, created_at)
                for symbol, price, timestamp in self._pending
            ],
        )

        # 计算实际插入的行数
        rows_inserted = cursor.rowcount
        duplicates_skipped = count - rows_inserted

        self._conn.commit()
        self.total_written += rows_inserted
        self.total_duplicates += duplicates_skipped
        self._pending.clear()
        self.pending_count = 0
        self._last_flush = time.monotonic()

        return {
            "count": rows_inserted,
            "total": self.total_written,
            "duplicates": duplicates_skipped,
            "total_duplicates": self.total_duplicates,
        }

    def cleanup_old_data(self) -> dict | None:
        """删除超过保留期限的旧数据."""
        cutoff_timestamp = time.time() - (self.retention_days * 24 * 3600)

        cursor = self._conn.execute(
            "DELETE FROM ticks WHERE timestamp < ?", (cutoff_timestamp,)
        )
        deleted = cursor.rowcount
        self._conn.commit()
        self._last_cleanup = time.monotonic()
        self.total_cleaned += deleted

        if deleted > 0:
            return {"deleted": deleted, "total_cleaned": self.total_cleaned}
        return None

    def get_stats(self):
        """获取数据库统计信息."""
        cursor = self._conn.execute("SELECT COUNT(*) FROM ticks")
        total_count = cursor.fetchone()[0]

        cursor = self._conn.execute(
            """
            SELECT
                symbol,
                COUNT(*) as count,
                MIN(price) as min_price,
                MAX(price) as max_price,
                AVG(price) as avg_price,
                MIN(timestamp) as first_ts,
                MAX(timestamp) as last_ts
            FROM ticks
            GROUP BY symbol
            ORDER BY symbol
            """
        )
        stats = cursor.fetchall()

        return {"total_count": total_count, "by_symbol": stats}

    def close(self):
        """关闭数据库连接."""
        self.flush()
        self._conn.close()

    def backup_db(self) -> dict | None:
        """定期备份数据库到 bak 目录，并清理旧备份."""
        try:
            self.backup_dir.mkdir(parents=True, exist_ok=True)
            backup_name = (
                datetime.now(tz=timezone(timedelta(hours=-8))).strftime("%Y%m%d_%H%M%S")
                + ".db"
            )
            backup_path = self.backup_dir / backup_name
            shutil.copy2(self.db_path, backup_path)
            self._prune_backups()
            return {"path": str(backup_path)}
        except Exception as exc:
            return {"error": str(exc)}

    def _prune_backups(self) -> None:
        backups = sorted(self.backup_dir.glob("*.db"), key=lambda p: p.stat().st_mtime)
        total = sum(p.stat().st_size for p in backups)
        while backups and total > self.backup_max_bytes:
            oldest = backups.pop(0)
            total -= oldest.stat().st_size
            try:
                oldest.unlink()
            except Exception:
                break


class LiveDisplay:
    """管理实时显示界面."""

    def __init__(self, db: TickDatabase, symbols: list[str]):
        self.db = db
        self.symbols = symbols
        self.recent_ticks = deque(maxlen=RECENT_TICKS_SIZE)
        self.tick_count = 0
        self.start_time = time.time()
        self.last_tick_time = None
        self.tick_rates = deque(maxlen=60)  # 保存最近60秒的速率

    def add_tick(self, symbol: str, price: float, timestamp: float):
        """添加新的 tick."""
        # 将UTC时间戳转换为东八区时间
        dt = datetime.fromtimestamp(timestamp, tz=TIMEZONE_CST)
        self.recent_ticks.append(
            {
                "symbol": symbol,
                "price": price,
                "timestamp": timestamp,
                "time_str": dt.strftime("%H:%M:%S"),
            }
        )
        self.tick_count += 1

        # 计算速率
        now = time.time()
        if self.last_tick_time:
            rate = 1.0 / (now - self.last_tick_time) if now > self.last_tick_time else 0
            self.tick_rates.append(rate)
        self.last_tick_time = now

    def get_avg_rate(self) -> float:
        """获取平均接收速率."""
        if not self.tick_rates:
            return 0.0
        return sum(self.tick_rates) / len(self.tick_rates)

    def generate_header(self) -> Panel:
        """生成头部信息面板."""
        uptime = timedelta(seconds=int(time.time() - self.start_time))
        days = uptime.days
        hours, remainder = divmod(uptime.seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        uptime_str = f"{days}d:{hours:02d}h:{minutes:02d}m:{seconds:02d}s"
        avg_rate = self.get_avg_rate()

        info_text = Text()
        info_text.append("🚀 Weex 实时数据采集系统  ", style="bold cyan")
        info_text.append(f"⏱️ {uptime_str}  ", style="cyan")
        info_text.append(f"📈 {avg_rate:.1f} ticks/秒\n", style="green")
        info_text.append(f"📡 {WEEX_WS_URL}\n", style="yellow")
        info_text.append("📊 监控: ", style="dim")
        info_text.append(f"{', '.join(self.symbols)}  ", style="green")
        info_text.append("💾 DB: ", style="dim")
        info_text.append(f"{self.db.db_path}", style="yellow")

        return Panel(info_text, title="[bold]系统信息[/bold]", border_style="blue")

    def generate_recent_ticks_table(self) -> Table:
        """生成最近数据表格."""
        table = Table(
            title="📊 实时数据流",
            show_header=True,
            header_style="bold magenta",
            expand=True,
        )
        table.add_column("时间", style="cyan", width=10)
        table.add_column("交易对", style="yellow", width=12)
        table.add_column("价格", justify="right", style="green", width=15)
        table.add_column("时间戳", style="dim", width=12)

        for tick in reversed(self.recent_ticks):
            table.add_row(
                tick["time_str"],
                tick["symbol"],
                f"{tick['price']:.4f}",
                f"{tick['timestamp']:.0f}",
            )

        # 填充空行
        for _ in range(RECENT_TICKS_SIZE - len(self.recent_ticks)):
            table.add_row("--:--:--", "---", "---", "---")

        return table

    def generate_stats_panel(self) -> Panel:
        """生成统计信息面板."""
        stats = self.db.get_stats()
        uptime = timedelta(seconds=int(time.time() - self.start_time))
        days = uptime.days
        hours, remainder = divmod(uptime.seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        uptime_str = f"{days}d:{hours:02d}h:{minutes:02d}m:{seconds:02d}s"

        stats_text = Text()
        stats_text.append("📈 实时统计\n\n", style="bold yellow")

        stats_text.append("运行时长: ", style="dim")
        stats_text.append(f"{uptime_str}\n", style="cyan bold")

        # 运行统计 - 更紧凑的格式
        stats_text.append("本次接收: ", style="dim")
        stats_text.append(f"{self.tick_count:,}  ", style="cyan bold")
        stats_text.append("待写入: ", style="dim")
        stats_text.append(f"{self.db.pending_count}  ", style="yellow")
        stats_text.append("本次写入: ", style="dim")
        stats_text.append(f"{self.db.total_written:,}\n", style="green bold")

        stats_text.append("已清理: ", style="dim")
        stats_text.append(f"{self.db.total_cleaned:,}  ", style="red")
        stats_text.append("跳过重复: ", style="dim")
        stats_text.append(f"{self.db.total_duplicates:,}  ", style="magenta")
        stats_text.append("DB总记录: ", style="dim")
        stats_text.append(f"{stats['total_count']:,}\n\n", style="cyan bold")

        # 各交易对统计 - 紧凑格式
        if stats["by_symbol"]:
            stats_text.append("按交易对统计:\n", style="bold cyan")
            for symbol, count, min_p, max_p, avg_p, first_ts, last_ts in stats[
                "by_symbol"
            ]:
                age_hours = (time.time() - first_ts) / 3600
                stats_text.append(f"  {symbol}: ", style="yellow bold")
                stats_text.append(f"{count:,} 条  ", style="green")
                stats_text.append("均价: ", style="dim")
                stats_text.append(f"{avg_p:.2f}  ", style="cyan")
                stats_text.append("范围: ", style="dim")
                stats_text.append(f"[{min_p:.2f}-{max_p:.2f}]  ", style="dim")
                stats_text.append("跨度: ", style="dim")
                stats_text.append(f"{age_hours:.1f}h\n", style="dim")

        return Panel(stats_text, title="[bold]统计信息[/bold]", border_style="green")

    def generate_layout(self) -> Layout:
        """生成完整布局."""
        layout = Layout()
        layout.split_column(
            Layout(name="header", size=6),
            Layout(name="body"),
            Layout(name="footer", size=10),
        )

        layout["header"].update(self.generate_header())
        layout["body"].update(self.generate_recent_ticks_table())
        layout["footer"].update(self.generate_stats_panel())

        return layout


async def run_collector(
    symbols: list[str],
    db_path: Path,
    batch_size: int,
    flush_interval: float,
    retention_days: int,
    cleanup_interval: float,
):
    """运行数据采集器."""
    # 初始化数据库
    db = TickDatabase(db_path, batch_size, flush_interval, retention_days)

    # 初始化显示
    display = LiveDisplay(db, symbols)

    # 创建 weex source
    source = WeexSource(url=WEEX_WS_URL, symbols=symbols)

    # 设置优雅退出
    shutdown_event = asyncio.Event()

    def signal_handler(_sig, _frame):
        if not shutdown_event.is_set():
            shutdown_event.set()

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    # 使用 Rich Live 实时更新显示
    live = None
    stream = source.stream()
    try:
        with Live(
            display.generate_layout(),
            console=console,
            refresh_per_second=4,
            screen=True,
        ) as live:
            while not shutdown_event.is_set():
                try:
                    tick = await asyncio.wait_for(stream.__anext__(), timeout=1.0)
                except asyncio.TimeoutError:
                    live.update(display.generate_layout())
                    continue
                except StopAsyncIteration:
                    console.print("[yellow]⚠️ 行情流结束，正在重新连接...[/yellow]")
                    await asyncio.sleep(1.0)
                    stream = source.stream()
                    continue

                # 添加到显示
                display.add_tick(tick.symbol, tick.price, tick.ts)

                # 保存到数据库
                db.add_tick(tick.symbol, tick.price, tick.ts)

                # 更新显示
                live.update(display.generate_layout())

    except asyncio.CancelledError:
        pass
    except KeyboardInterrupt:
        pass
    except Exception as e:
        if live:
            live.stop()
        console.print(f"\n[red]❌ 发生错误: {e}[/red]")
        import traceback

        traceback.print_exc()
    finally:
        try:
            await stream.aclose()
        except Exception:
            pass
        # 清理
        console.print("\n[yellow]💾 正在保存缓冲数据...[/yellow]")
        db.flush()

        # 最后一次清理
        cleanup_result = db.cleanup_old_data()
        if cleanup_result:
            console.print(
                f"[yellow]🗑️  清理了 {cleanup_result['deleted']} 条旧数据[/yellow]"
            )

        # 显示最终统计
        stats = db.get_stats()
        console.print("\n[bold green]📊 最终统计:[/bold green]")
        console.print(f"   本次运行接收: {display.tick_count:,} 条 tick")
        console.print(f"   已写入数据库: {db.total_written:,} 条")
        console.print(f"   数据库总记录: {stats['total_count']:,} 条")

        for symbol, count, _min_p, _max_p, _avg_p, _first_ts, _last_ts in stats[
            "by_symbol"
        ]:
            console.print(f"   {symbol}: {count:,} 条记录")

        db.close()
        console.print("\n[green]✓ 数据库已安全关闭[/green]")
        console.print("[bold green]程序已退出[/bold green]")


@app.command()
def main(
    symbols: list[str] = typer.Option(
        DEFAULT_SYMBOLS, "--symbols", "-s", help="要监控的交易对列表"
    ),
    db_path: Path = typer.Option(
        DEFAULT_DB_PATH, "--db-path", "-d", help="SQLite 数据库文件路径"
    ),
    batch_size: int = typer.Option(
        DEFAULT_BATCH_SIZE, "--batch-size", "-b", help="批量写入大小"
    ),
    flush_interval: float = typer.Option(
        DEFAULT_FLUSH_INTERVAL, "--flush-interval", "-f", help="刷新间隔（秒）"
    ),
    retention_days: int = typer.Option(
        DEFAULT_RETENTION_DAYS, "--retention-days", "-r", help="数据保留天数"
    ),
    cleanup_interval: float = typer.Option(
        DEFAULT_CLEANUP_INTERVAL, "--cleanup-interval", "-c", help="清理间隔（秒）"
    ),
):
    """
    Weex 实时数据采集系统

    实时抓取 weex 交易对数据并存储到 SQLite 数据库，
    自动清理超过保留期限的旧数据。

    按 Ctrl+C 可优雅退出并保存数据。
    """
    asyncio.run(
        run_collector(
            symbols=symbols,
            db_path=db_path,
            batch_size=batch_size,
            flush_interval=flush_interval,
            retention_days=retention_days,
            cleanup_interval=cleanup_interval,
        )
    )


if __name__ == "__main__":
    app()
