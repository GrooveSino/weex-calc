# weex-calc

一组用于 Weex/Binance 数据采集、Beta 计算与可视化的工具集。

## 环境准备

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 脚本说明（scripts/）

### `scripts/append_db.py`
持续写入行情数据到 SQLite（用于 beta 计算的数据源）。

### `scripts/v1/beta_v1.py`
多窗口 TUI 监控（保守/平衡/激进）实时显示 beta 与相关性。

### `scripts/v2/beta_v2.py`
Beta v2 监控（动态权重 + EMA + Web 仪表盘）。

### `scripts/beta_report.py`
离线生成历史 beta/相关性报告（Plotly HTML）。

### `scripts/v1/beta_v1_ws_server.py`
通过 WebSocket 提供 beta/相关性数据（鉴权 + 限频）。

### `scripts/v2/beta_v2_ws_server.py`
通过 WebSocket 提供 beta_v2 数据（鉴权 + 限频）。

### `scripts/check_timezone.sh`
检查系统时区设置（用于确认 CST/UTC+8）。

### `scripts/run_append_db.sh`
启动 append_db 的辅助脚本。

### `scripts/verify_timestamps.py`
验证 ticks 表的时间戳连续性与覆盖范围。

## 主要入口（可选）

```bash
python3 main.py --help
```

## 文档

- `doc/beta_ws_server.md`：WS 服务部署与客户端调用说明
- `doc/architecture-refactor.md`：重构方案说明
