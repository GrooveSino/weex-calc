#!/bin/bash
# 检查服务器时区配置

echo "=== 服务器时区信息 ==="
echo ""
echo "1. 当前时区设置:"
timedatectl 2>/dev/null || cat /etc/timezone 2>/dev/null || echo $TZ

echo ""
echo "2. 当前系统时间:"
date

echo ""
echo "3. 当前时间（各时区）:"
echo "  本地时间: $(date)"
echo "  UTC时间:  $(date -u)"
echo "  东八区:   $(TZ=Asia/Shanghai date)"

echo ""
echo "4. Python 检测到的时区:"
python3 -c "
import time
import datetime
print(f'  时间戳: {time.time()}')
print(f'  本地时间: {datetime.datetime.now()}')
print(f'  UTC时间: {datetime.datetime.utcnow()}')
print(f'  时区偏移: {time.timezone / 3600} 小时')
"
