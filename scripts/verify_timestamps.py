#!/usr/bin/env python3
"""验证数据库中的时间戳是否正确"""

import sqlite3
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path

# 东八区
CST = timezone(timedelta(hours=8))


def verify_timestamps():
    db_path = Path("data/weex.db")

    if not db_path.exists():
        print("❌ 数据库文件不存在")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    print("=" * 80)
    print("数据库时间戳验证")
    print("=" * 80)
    print()

    # 1. 当前真实时间
    now = time.time()
    print("【当前真实时间】")
    print(f"  时间戳:    {now:.0f}")
    print(
        f"  UTC时间:   {datetime.fromtimestamp(now, tz=timezone.utc).strftime('%Y-%m-%d %H:%M:%S')}"
    )
    print(
        f"  东八区:    {datetime.fromtimestamp(now, tz=CST).strftime('%Y-%m-%d %H:%M:%S')}"
    )
    print()

    # 2. 查看数据库中最新的几条记录
    cursor.execute("""
        SELECT symbol, price, timestamp, created_at
        FROM ticks
        ORDER BY id DESC
        LIMIT 5
    """)

    print("【数据库中最新的5条记录】")
    print(
        f"{'交易对':<12} {'价格':<12} {'时间戳':<15} {'UTC时间':<20} {'东八区时间':<20}"
    )
    print("-" * 80)

    for symbol, price, ts, created_at in cursor.fetchall():
        utc_time = datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%H:%M:%S")
        cst_time = datetime.fromtimestamp(ts, tz=CST).strftime("%H:%M:%S")
        print(f"{symbol:<12} {price:<12.2f} {ts:<15.0f} {utc_time:<20} {cst_time:<20}")

    print()

    # 3. 对比分析
    cursor.execute("SELECT MAX(timestamp) FROM ticks")
    latest_ts = cursor.fetchone()[0]

    time_diff = now - latest_ts

    print("【时间差分析】")
    print(f"  数据库最新时间戳: {latest_ts:.0f}")
    print(f"  当前时间戳:       {now:.0f}")
    print(f"  时间差:           {time_diff:.0f} 秒 ({time_diff / 60:.1f} 分钟)")
    print()

    # 4. 判断
    print("【结论】")
    if time_diff < 300:  # 5分钟内
        print("  ✅ 时间戳正确！数据库存储的是正确的 UTC 时间戳")
        print("  ✅ 只需要在显示时转换为东八区即可")
        print("  ✅ 不需要迁移数据！")
        print()
        print("【建议操作】")
        print("  1. 直接启动新版 append_db.py")
        print("  2. 新版会自动用东八区显示所有数据（包括旧数据）")
        print("  3. 等待1-2分钟后停止旧脚本")
    else:
        print(f"  ⚠️  最新数据距离现在 {time_diff / 60:.1f} 分钟")
        print("  可能旧脚本已停止，或者有其他问题")
        print()
        print("【检查建议】")
        print("  1. 确认旧脚本是否在运行")
        print("  2. 检查网络连接")

    print()
    print("=" * 80)

    # 5. 演示时区转换
    print()
    print("【时区转换演示】")
    print(f"假设数据库中的时间戳是: {latest_ts:.0f}")
    print()

    dt_utc = datetime.fromtimestamp(latest_ts, tz=timezone.utc)
    dt_cst = datetime.fromtimestamp(latest_ts, tz=CST)
    dt_system = datetime.fromtimestamp(latest_ts)

    print("  同一个时间戳可以显示为不同时区的时间：")
    print(f"  UTC时间（格林威治）:        {dt_utc.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  东八区（北京时间）:         {dt_cst.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  系统本地时区:              {dt_system.strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    print(f"  时间戳本身（{latest_ts:.0f}）是正确的，只是显示方式不同！")
    print()

    conn.close()


if __name__ == "__main__":
    try:
        verify_timestamps()
    except Exception as e:
        print(f"❌ 错误: {e}")
        import traceback

        traceback.print_exc()
