#!/bin/bash
# Weex 数据采集脚本启动器

# 默认运行
# python append_db.py

# 后台运行（推荐用于服务器）
nohup python append_db.py > logs/append_db.log 2>&1 &
echo "数据采集进程已在后台启动"
echo "查看日志: tail -f logs/append_db.log"
echo "停止进程: pkill -f append_db.py"

# 自定义参数示例：
# python append_db.py \
#   --symbols BTCUSDT ETHUSDT BNBUSDT \
#   --db-path data/custom.db \
#   --batch-size 200 \
#   --flush-interval 10 \
#   --retention-days 14
