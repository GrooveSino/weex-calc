#!/usr/bin/env python3
"""数据库迁移脚本：为现有数据库添加唯一约束，防止重复数据。

使用场景：
- 如果你已经有一个没有唯一约束的旧数据库
- 运行此脚本会创建一个带唯一约束的新表
- 并且会去除重复数据（保留每个 symbol+timestamp 组合的第一条记录）
"""
import sqlite3
import sys
from pathlib import Path

from rich.console import Console
from rich.progress import track

console = Console()


def migrate_database(db_path: Path):
    """迁移数据库，添加唯一约束并去除重复数据."""

    if not db_path.exists():
        console.print(f"[yellow]数据库文件不存在: {db_path}[/yellow]")
        console.print("[green]新数据库将自动包含唯一约束，无需迁移[/green]")
        return

    console.print(f"\n[bold cyan]开始迁移数据库: {db_path}[/bold cyan]\n")

    # 备份数据库
    backup_path = db_path.with_suffix('.db.backup')
    console.print(f"[yellow]1. 创建备份: {backup_path}[/yellow]")
    import shutil
    shutil.copy2(db_path, backup_path)
    console.print("[green]   ✓ 备份完成[/green]\n")

    # 连接数据库
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # 检查现有表结构
    console.print("[yellow]2. 检查现有表结构[/yellow]")
    cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='ticks'")
    result = cursor.fetchone()

    if not result:
        console.print("[red]   ✗ 未找到 ticks 表[/red]")
        conn.close()
        return

    existing_schema = result[0]
    console.print(f"   现有结构:\n   {existing_schema}\n")

    # 检查是否已有唯一约束
    if "UNIQUE" in existing_schema.upper():
        console.print("[green]   ✓ 数据库已包含唯一约束，无需迁移[/green]")
        conn.close()
        return

    # 统计数据
    console.print("[yellow]3. 统计数据[/yellow]")
    cursor.execute("SELECT COUNT(*) FROM ticks")
    total_records = cursor.fetchone()[0]
    console.print(f"   总记录数: {total_records:,}\n")

    # 查找重复数据
    console.print("[yellow]4. 查找重复数据[/yellow]")
    cursor.execute("""
        SELECT symbol, timestamp, COUNT(*) as cnt
        FROM ticks
        GROUP BY symbol, timestamp
        HAVING cnt > 1
    """)
    duplicates = cursor.fetchall()
    duplicate_count = len(duplicates)

    if duplicate_count > 0:
        total_duplicate_rows = sum(cnt - 1 for _, _, cnt in duplicates)
        console.print(f"   发现 {duplicate_count:,} 组重复数据")
        console.print(f"   将删除 {total_duplicate_rows:,} 条重复记录\n")
    else:
        console.print("[green]   ✓ 未发现重复数据\n[/green]")

    # 创建新表
    console.print("[yellow]5. 创建新表结构（带唯一约束）[/yellow]")
    cursor.execute("""
        CREATE TABLE ticks_new (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol TEXT NOT NULL,
            price REAL NOT NULL,
            timestamp REAL NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(symbol, timestamp)
        )
    """)
    console.print("[green]   ✓ 新表创建成功[/green]\n")

    # 迁移数据（自动去重）
    console.print("[yellow]6. 迁移数据（自动去除重复）[/yellow]")
    cursor.execute("""
        INSERT OR IGNORE INTO ticks_new (symbol, price, timestamp, created_at)
        SELECT symbol, price, timestamp, created_at
        FROM ticks
        ORDER BY id
    """)

    cursor.execute("SELECT COUNT(*) FROM ticks_new")
    new_count = cursor.fetchone()[0]
    removed = total_records - new_count

    console.print(f"   迁移完成: {new_count:,} 条记录")
    if removed > 0:
        console.print(f"   [red]已去除: {removed:,} 条重复记录[/red]\n")
    else:
        console.print()

    # 删除旧表，重命名新表
    console.print("[yellow]7. 替换旧表[/yellow]")
    cursor.execute("DROP TABLE ticks")
    cursor.execute("ALTER TABLE ticks_new RENAME TO ticks")
    console.print("[green]   ✓ 表替换完成[/green]\n")

    # 重建索引
    console.print("[yellow]8. 重建索引[/yellow]")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_ticks_symbol_ts ON ticks(symbol, timestamp)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_ticks_timestamp ON ticks(timestamp)")
    console.print("[green]   ✓ 索引创建完成[/green]\n")

    # 提交并关闭
    conn.commit()
    conn.close()

    # 显示摘要
    console.print("[bold green]✓ 迁移完成！[/bold green]\n")
    console.print("摘要:")
    console.print(f"  原始记录: {total_records:,}")
    console.print(f"  迁移记录: {new_count:,}")
    console.print(f"  去除重复: {removed:,}")
    console.print(f"\n  备份文件: {backup_path}")
    console.print("\n[dim]提示: 如果一切正常，可以删除备份文件[/dim]")


if __name__ == "__main__":
    # 默认数据库路径
    db_path = Path("data/weex_ticks.db")

    # 可选：从命令行参数获取路径
    if len(sys.argv) > 1:
        db_path = Path(sys.argv[1])

    try:
        migrate_database(db_path)
    except Exception as e:
        console.print(f"\n[bold red]错误: {e}[/bold red]")
        import traceback
        traceback.print_exc()
        sys.exit(1)
